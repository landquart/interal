#include <array>
#include <cstdint>
#include <deque>
#include <vector>
#include <cstring>

extern "C" {
static constexpr int NBIT=512;
static constexpr int NW=NBIT/64;
struct Node {
    std::array<int,26> next{};
    std::array<uint64_t,NW> out{};
    int fail=0;
};
struct Automaton { std::vector<Node> nodes{Node{}}; bool ready=false; };
Automaton* new_ac() {return new Automaton();}
int ac_add(Automaton* a,const char* s,int id) {
    if (!a || a->ready || id<0 || id>=NBIT || !s || !*s) return -1;
    int u=0;
    for (;*s;s++) {
        const int c=*s-'a';
        if (c<0 || c>=26) return -2;
        if(!a->nodes[u].next[c]){
            a->nodes[u].next[c]=int(a->nodes.size());
            a->nodes.push_back(Node{});
        }
        u=a->nodes[u].next[c];
    }
    a->nodes[u].out[id/64]|=(uint64_t(1)<<(id%64));
    return 0;
}
int ac_build(Automaton* a) {
    if (!a || a->ready) return -1;
    std::deque<int> q;
    for(int c=0;c<26;c++)if(a->nodes[0].next[c])q.push_back(a->nodes[0].next[c]);
    while(!q.empty()){
        int u=q.front();q.pop_front();
        for(int c=0;c<26;c++){
            int b=a->nodes[u].next[c], f=a->nodes[a->nodes[u].fail].next[c];
            if(b) {
                a->nodes[b].fail=f;
                for(int i=0;i<NW;i++)a->nodes[b].out[i]|=a->nodes[f].out[i];
                q.push_back(b);
            } else a->nodes[u].next[c]=f;
        }
    }
    a->ready=true;
    return 0;
}
void ac_find(const Automaton* a,const char* s,uint64_t* out) {
    for(int i=0;i<NW;i++)out[i]=0;
    if(!a || !a->ready || !s) return;
    int u=0;
    for(;*s;s++){
        const int c=*s-'a';
        if(c<0||c>=26){u=0;continue;}
        u=a->nodes[u].next[c];
        for(int i=0;i<NW;i++)out[i]|=a->nodes[u].out[i];
    }
}
void ac_free(Automaton* a) {delete a;}
}
