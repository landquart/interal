// Index every minimum 14-gram in windows of 11. Two equal 24-word
// spans necessarily select a common anchor. Verify word equality on extension.
#include <bits/stdc++.h>
using namespace std;
using U=uint64_t;
struct Anchor{int doc,pos;};
U hashword(string_view s){
 U h=14695981039346656037ULL;
 for(unsigned char c:s) h=(h^c)*1099511628211ULL;
 return h;
}
int main(){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 vector<vector<U>> docs;docs.reserve(1130000);
 unordered_map<U,Anchor> index;index.reserve(8000000);
 unordered_map<U,int> exact;exact.reserve(1130000);
 string line;
 for(int d=0;getline(cin,line);d++){
  vector<U> w; size_t a=0;
  while(a<line.size()){
   size_t b=line.find(' ',a); if(b==string::npos)b=line.size();
   w.push_back(hashword(string_view(line).substr(a,b-a))); a=b+1;
  }
  int n=w.size();docs.push_back(move(w));auto &cur=docs.back();
  if(n==0)continue;
  auto it=exact.emplace(hashword(line),d);
  if(!it.second && docs[it.first->second]==cur){
   cout<<d<<" 0 "<<n<<" "<<it.first->second<<" 0 exact\n";continue;
  }
  if(n<24)continue;
  vector<U> h(n-13);vector<pair<U,int>> todo;
  for(int j=0;j+14<=n;j++){
   U k=1;for(int u=j;u<j+14;u++) k=k*11995408973635179863ULL+cur[u]; h[j]=k;
  }
  int last=-1,stop=0;
  for(int j=0;j+24<=n;j++){
   int s=min_element(h.begin()+j,h.begin()+j+11)-h.begin();
   if(s==last)continue;last=s;
   auto r=index.find(h[s]);
   if(r==index.end()){todo.emplace_back(h[s],s);continue;}
   if(j+24<=stop)continue;
   auto [p,k]=r->second;auto &prev=docs[p];int left=s,right=s;
   while(left>0&&k+left>s&&cur[left-1]==prev[k+left-s-1])left--;
   while(right<n&&k+right-s<(int)prev.size()&&cur[right]==prev[k+right-s])right++;
   if(right-left>=24&&right>stop){
    int start=max(left,stop);
    cout<<d<<" "<<start<<" "<<right<<" "<<p<<" "<<k+start-s<<" span\n";stop=right;
   }
  }
  for(auto [key,s]:todo)index.emplace(key,Anchor{d,s});
 }
 cerr<<"rows="<<docs.size()<<" anchors="<<index.size()<<"\n";
}
