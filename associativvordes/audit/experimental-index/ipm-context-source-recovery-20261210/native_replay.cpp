// Single-pass native contextual replay. Exact raw histogram is independently
// checked by the Python collector. No inferred lemma for an unaligned token.
#include <libxml/parser.h>
#include <libxml/tree.h>
#include <zip.h>
#include <unicode/unistr.h>
#include <unicode/normalizer2.h>
#include <unicode/locid.h>
#include <algorithm>
#include <atomic>
#include <cstdint>
#include <exception>
#include <fstream>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <thread>
#include <unordered_map>
#include <unordered_set>
#include <vector>
using namespace std;
using Count=uint64_t;
using Hist=unordered_map<string,Count>;
using Doc=unique_ptr<xmlDoc,decltype(&xmlFreeDoc)>;
struct Tok { string surface,normalized,lemma,pos; };
using Sentence=vector<Tok>;
struct Text {unordered_map<string,Sentence> sents; Sentence outside; bool unique=true;};
struct Entry {string raw,parsed;};
struct Result {Hist raw,typed; vector<string> badraw,badparsed; Count docs=0,total=0,sents=0,matched=0;};
void need(bool x,const char* m){if(!x)throw runtime_error(m);}
string lower(string w,bool nfc=false){
    bool ascii=true;
    for(unsigned char c:w)if(c>=128){ascii=false;break;}
    if(ascii){for(char &c:w)if(c>='A'&&c<='Z')c+='a'-'A';return w;}
    icu::UnicodeString u=icu::UnicodeString::fromUTF8(w);
    if(nfc){UErrorCode e=U_ZERO_ERROR;auto n=icu::Normalizer2::getNFCInstance(e);need(U_SUCCESS(e),"NFC");
        icu::UnicodeString v;n->normalize(u,v,e);need(U_SUCCESS(e),"normalize");u=std::move(v);}
    u.toLower(icu::Locale::getRoot());string out;u.toUTF8String(out);return out;
}
string attr(xmlNode* n,const char* k){xmlChar* p=xmlGetProp(n,BAD_CAST k);if(!p)return "";string r((char*)p);xmlFree(p);return r;}
string content(xmlNode* n){xmlChar* p=xmlNodeGetContent(n);if(!p)return "";string r((char*)p);xmlFree(p);return r;}
bool tag(xmlNode* n,const char* s){return n->type==XML_ELEMENT_NODE&&xmlStrEqual(n->name,BAD_CAST s);}
bool field(const string &x){return !x.empty()&&x!="_"&&x.find_first_of("\t\r\n")==string::npos;}
void walk(xmlNode* n,Text& t,Sentence* s,bool parsed){
    for(;n;n=n->next){if(n->type!=XML_ELEMENT_NODE)continue;
        if(tag(n,"s")){
            auto id=attr(n,"id");auto [it,ok]=t.sents.try_emplace(id);
            if(!ok||id.empty()){t.unique=false;walk(n->children,t,&t.outside,parsed);}
            else walk(n->children,t,&it->second,parsed);
        }else if(tag(n,"w")){
            Tok a;a.surface=lower(content(n));a.normalized=lower(a.surface,true);
            if(parsed){a.lemma=lower(attr(n,"lemma"),true);a.pos=attr(n,"upos");}
            (s?*s:t.outside).push_back(std::move(a));
        }else walk(n->children,t,s,parsed);
    }
}
Text parse(const string& b,bool parsed){
    need(b.size()<2147483647,"XML size");
    Doc d(xmlReadMemory(b.data(),int(b.size()),nullptr,nullptr,XML_PARSE_NONET|XML_PARSE_NOERROR|XML_PARSE_NOWARNING|XML_PARSE_COMPACT),xmlFreeDoc);
    if(!d)throw runtime_error("XML parse");Text t;walk(xmlDocGetRootElement(d.get()),t,nullptr,parsed);return t;
}
struct Zip {zip_t* z; explicit Zip(const string &p){int e=0;z=zip_open(p.c_str(),ZIP_RDONLY,&e);need(z,"zip open");}~Zip(){zip_close(z);}
    string read(const string &name){zip_stat_t s;zip_stat_init(&s);need(zip_stat(z,name.c_str(),0,&s)==0,"zip stat");
        need(s.size<2147483647,"member size");zip_file_t* f=zip_fopen(z,name.c_str(),0);need(f,"zip member");
        string b(s.size,'\0');zip_int64_t pos=0;while(pos<(zip_int64_t)s.size){auto n=zip_fread(f,b.data()+pos,s.size-pos);if(n<=0){zip_fclose(f);throw runtime_error("zip read");}pos+=n;}
        char extra;auto n=zip_fread(f,&extra,1);int c=zip_fclose(f);need(n==0&&c==0,"zip CRC/EOF");return b;}
};
void observe(const Sentence& raw,const Sentence* parsed,const unordered_set<string>& wanted,Result& r){
    for(auto &t:raw){r.total++;if(wanted.count(t.surface))r.raw[t.surface]++;}
    if(!parsed)return;r.sents++;
    string a,b;for(auto &t:raw)a+=t.normalized;for(auto &t:*parsed)b+=t.normalized;
    if(a!=b)return;
    size_t i=0,j=0,pr=0,pp=0;bool any=false;
    while(i<raw.size()&&j<parsed->size()){
        auto &x=raw[i];auto &y=(*parsed)[j];size_t er=pr+x.normalized.size(),ep=pp+y.normalized.size();
        if(pr==pp&&er==ep&&er>pr&&x.normalized==y.normalized&&wanted.count(x.surface)&&field(y.lemma)&&field(y.pos)){
            r.typed[x.surface+"\t"+y.lemma+"\t"+y.pos]++;any=true;
        }
        if(er<=ep){pr=er;i++;}
        if(ep<=er){pp=ep;j++;}
    }
    r.matched+=any;
}
void writehist(const string& path,const Hist &h){ofstream f(path);need(bool(f),"hist output");for(auto &p:h)f<<p.first<<'\t'<<p.second<<'\n';need(bool(f),"hist write");}
int main(int argc,char** argv){
    try{
        need(argc==7,"usage: native_replay raw.zip parsed.zip plan.tsv wanted.txt outprefix threads");
        xmlInitParser();string raw=argv[1],parsed=argv[2],prefix=argv[5];int n=stoi(argv[6]);need(n>=1&&n<=16,"threads");
        vector<Entry> plan;string line;ifstream p(argv[3]);while(getline(p,line)){auto k=line.find('\t');need(k!=string::npos,"plan row");plan.push_back({line.substr(0,k),line.substr(k+1)});}
        unordered_set<string> wanted;ifstream w(argv[4]);while(getline(w,line))need(wanted.insert(line).second,"duplicate word");
        need(!plan.empty()&&!wanted.empty(),"input files");vector<Result> results(n);atomic<size_t> next{0};vector<thread> workers;atomic<bool> fail{false};vector<string> errors(n);
        for(int k=0;k<n;k++)workers.emplace_back([&,k]{
            try{Zip rz(raw),pz(parsed);auto &r=results[k];while(!fail){
                size_t i=next.fetch_add(1);if(i>=plan.size())break;auto &e=plan[i];Text rt,pt;
                try{rt=parse(rz.read(e.raw),false);}catch(const exception&){r.badraw.push_back(e.raw);continue;}
                bool ok=false;if(!e.parsed.empty())try{pt=parse(pz.read(e.parsed),true);ok=rt.unique&&pt.unique;}catch(const exception&){r.badparsed.push_back(e.raw);}
                for(auto &s:rt.sents){const Sentence* q=nullptr;if(ok){auto it=pt.sents.find(s.first);if(it!=pt.sents.end())q=&it->second;}observe(s.second,q,wanted,r);}
                observe(rt.outside,nullptr,wanted,r);r.docs++;
                if((i+1)%5000==0)cerr<<"NATIVE_DOCS "<<i+1<<"/"<<plan.size()<<'\n';
            }}catch(const exception&e){errors[k]=e.what();fail=true;}
        });
        for(auto &t:workers)t.join();if(fail){for(auto &e:errors)if(!e.empty())cerr<<e<<'\n';return 2;}
        Result all;for(auto &r:results){for(auto &p:r.raw)all.raw[p.first]+=p.second;for(auto &p:r.typed)all.typed[p.first]+=p.second;all.docs+=r.docs;all.total+=r.total;all.sents+=r.sents;all.matched+=r.matched;all.badraw.insert(all.badraw.end(),r.badraw.begin(),r.badraw.end());all.badparsed.insert(all.badparsed.end(),r.badparsed.begin(),r.badparsed.end());}
        need(all.docs+all.badraw.size()==plan.size(),"document census");writehist(prefix+".raw.tsv",all.raw);writehist(prefix+".typed.tsv",all.typed);
        ofstream br(prefix+".badraw.txt"),bp(prefix+".badparsed.txt");for(auto &x:all.badraw)br<<x<<'\n';for(auto &x:all.badparsed)bp<<x<<'\n';
        ofstream stats(prefix+".stats.tsv");stats<<all.docs<<'\t'<<all.total<<'\t'<<all.sents<<'\t'<<all.matched<<'\n';
        cerr<<"NATIVE_DONE "<<all.docs<<" "<<all.total<<" "<<all.typed.size()<<'\n';return 0;
    }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}
}
