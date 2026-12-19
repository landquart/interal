#include <bits/stdc++.h>
using namespace std;
using U=uint64_t;
U mix(U x){
 x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
 x=(x^(x>>27))*0x94d049bb133111ebULL;
 return x^(x>>31);
}
vector<U> grams(const string &s){
 vector<U> w,g; U h=0;
 for(unsigned char c:s){
  if(c==' '){w.push_back(h);h=0;}else h=h*257+c;
 }
 w.push_back(h);
 if(w.size()<5)return {};
 for(size_t j=4;j<w.size();j++){
  U v=w[j-4]; for(int k=3;k>=0;k--)v=v*1000003+w[j-k];
  g.push_back(mix(v));
 }
 sort(g.begin(),g.end());g.erase(unique(g.begin(),g.end()),g.end());
 return g;
}
int main(){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 vector<vector<U>> docs;vector<int> order;
 unordered_map<string,int> exact;
 vector<int> parent,intersection;
 unordered_map<U,vector<int>> buckets;
 string s;
 while(getline(cin,s)){
  int id=docs.size();parent.push_back(-1);intersection.push_back(-1);
  string key=s.substr(0,64);auto [it,fresh]=exact.emplace(key,id);
  if(!fresh){parent[id]=it->second;docs.emplace_back();continue;}
  docs.push_back(grams(s.substr(65)));order.push_back(id);
 }
 stable_sort(order.begin(),order.end(),[&](int a,int b){return docs[a].size()>docs[b].size();});
 long long pairs=0;
 vector<int> visited(docs.size(),-1);
 for(int i:order){
  auto &a=docs[i];int n=a.size();
  if(n<15)continue;
  int lim=min(12,n);int best=0;
  for(int k=0;k<lim;k++){
   auto &bkt=buckets[a[k]];
   for(int j:bkt){
    auto &b=docs[j];int m=b.size();
    if(100*n<65*m||visited[j]==i)continue;
    visited[j]=i;pairs++;
    int x=0,y=0,z=0;
    while(x<n&&y<m){
     if(a[x]==b[y]){x++;y++;z++;}
     else if(a[x]<b[y])x++;else y++;
    }
    if((5*z>=4*(m+n-z)||100*z>=94*n)&&z>best){
      best=z;parent[i]=j;intersection[i]=z;
    }
   }
  }
  if(parent[i]<0)for(int k=0;k<lim;k++){
   auto &bkt=buckets[a[k]];if(bkt.size()<256)bkt.push_back(i);
  }
 }
 for(int i=0;i<int(parent.size());i++)if(parent[i]>=0){
  int j=parent[i],p=j;while(parent[p]>=0)p=parent[p];
  cout<<i<<'\t'<<j<<'\t'<<p<<'\t'<<intersection[i]<<'\t'<<docs[i].size()<<'\t'<<docs[j].size()<<'\n';
 }
 cerr<<docs.size()<<" documents "<<pairs<<" comparisons\n";
}
