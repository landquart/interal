// Conservative document-near-duplicate screening using sixteen independent minhash pairs.
// Input passed from Python is the normalized, space-delimited word sequence,
// not an accent-stripped or lemmatized text. Exact setwise Jaccard/containment decides exclusions.
#include <cstdint>
#include <vector>
#include <unordered_map>
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <string>
using namespace std;
using u=uint64_t;
static inline u mix(u x){x^=x>>30;x*=0xbf58476d1ce4e5b9ull;x^=x>>27;x*=0x94d049bb133111ebull;return x^(x>>31);}
static vector<u> shingles(const char*s,int k=5){
 vector<u> v;u ring[5]={},q=0,h=14695981039346656037ull,base=11400714785074694791ull,basek=1;
 for(int k0=0;k0<k;k0++)basek*=base;
 int n=0;
 for(;true;s++){unsigned char c=*s;if(c&&c!=32){h=(h^c)*1099511628211ull;continue;}
  u old=ring[n%k];ring[n%k]=h;q=q*base+h-(n>=k?old*basek:0);n++;if(n>=k)v.push_back(mix(q));h=14695981039346656037ull;if(!c)break;
 }
 return v;
}
extern "C" void sketch(const char*s,unsigned long long*out){auto v=shingles(s);for(int j=0;j<20;j++)out[j]=~0ull;
 for(auto h:v){for(int j=0;j<20;j++){u r=mix(h^mix(0x41534349494full+u(j)));out[j]=min(u(out[j]),r);}}}
extern "C" void similar(const char*a,const char*b, double *out){
 auto x=shingles(a),y=shingles(b);sort(x.begin(),x.end());x.erase(unique(x.begin(),x.end()),x.end());sort(y.begin(),y.end());y.erase(unique(y.begin(),y.end()),y.end());int hits=0;size_t i=0,j=0;
 while(i<x.size()&&j<y.size()){if(x[i]==y[j]){++hits;++i;++j;}else if(x[i]<y[j])++i;else ++j;}
 out[0]=double(hits)/max(size_t(1),x.size()+y.size()-hits);out[1]=double(hits)/max(size_t(1),min(x.size(),y.size()));}
// Hash-bucket chains: 64-bit band verified on hit, fixed <13 MiB heads,
// ~16 bytes/posted band (instead of one heavyweight map node per unique key).
struct Item {u key;int doc, next;};
static const uint32_t MASK=(1u<<20)-1;
struct Ix{vector<int> head,words,seen;vector<Item> items;int generation;unsigned long overflow;Ix():head(MASK+1,-1),generation(0),overflow(0){items.reserve(4100000);}};
extern "C" void *index_init(){return new Ix();}
static u kband(const unsigned long long*key,int j){return mix(key[2*j] ^ (key[2*j+1]*0x9E3779B97F4A7C15ULL) ^ mix(j+17));}
extern "C" int candidates(void*p,const unsigned long long*key,int w,int*out,int capacity){
 auto*x=(Ix*)p;int n=0;x->generation++;
 for(int j=0;j<10;j++){u k=kband(key,j);int cursor=x->head[uint32_t(k)&MASK],links=0;
   for(;cursor>=0&&links++<4000;cursor=x->items[cursor].next){if(x->items[cursor].key!=k)continue;int d=x->items[cursor].doc;if(x->seen[d]==x->generation)continue;x->seen[d]=x->generation;int v=x->words[d];if(100*min(v,w)<73*max(v,w))continue;if(n<capacity)out[n++]=d;else{x->overflow++;break;}}
   if(cursor>=0)x->overflow++;
 }return n;}
extern "C" void add(void*p,const unsigned long long*key,int doc,int w){auto*x=(Ix*)p;int old=x->words.size();if(doc>=old){x->words.resize(doc+1);x->seen.resize(doc+1);}x->words[doc]=w;
 for(int j=0;j<10;j++){u k=kband(key,j);uint32_t h=uint32_t(k)&MASK;int prev=x->head[h];int ni=x->items.size();x->items.push_back({k,doc,prev});x->head[h]=ni;}}
extern "C" uint64_t overflow(void*p){return ((Ix*)p)->overflow;}
