// c++ -O3 -std=c++17 solve.cpp -o solve && ./solve
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>
#include <tuple>
using namespace std;
using M=uint32_t;
using List=vector<M>;
long long nodes=0, selected=0, cases=0, retained=0;
size_t peak=0;
bool hit(const List& rows,M used,int left){
    ++nodes;
    M branch=0,packed=0;
    int limit=left;
    for(M m:rows) if(!(m&used)){
        if(!m||!left)return false;
        if(!branch)branch=m;
        if(!(m&packed)){
            if(--limit<0)return false;
            packed|=m;
        }
    }
    if(!branch)return true;
    ++selected;
    for(;branch;branch&=branch-1)
        if(hit(rows,used|(branch&-branch),left-1))return true;
    return false;
}
struct Grid{
    vector<vector<unsigned char>> safe;
    vector<pair<M,int>> pool;
    Grid(int d,int radius,int cap):safe(cap+1,vector<unsigned char>(d/2+1,1)){
        for(int a=0;a<=d/2;a++){
            M mask=0;
            for(int v=1;v<=cap;v++){
                int r=a*v%d;
                if(min(r,d-r)<d/16+radius*v){
                    safe[v][a]=0;
                    if(v<=31)mask|=M(1)<<(v-1);
                }
            }
            pool.push_back({mask,a});
        }
        sort(pool.begin(),pool.end(),[](auto u,auto v){
            return make_pair(__builtin_popcount(u.first),u)<make_pair(__builtin_popcount(v.first),v);
        });
    }
    bool pass(int x=0,int y=0,int z=0){
        List rows;
        rows.reserve(512);
        for(auto [m,a]:pool){
            if(!rows.empty() && rows.back()==m)continue;
            if(safe[x][a]&&safe[y][a]&&safe[z][a])rows.push_back(m);
        }
        ++cases;retained+=rows.size();peak=max(peak,rows.size());
        if(!hit(rows,0,12))return true;
        cout<<"unresolved "<<x<<" "<<y<<" "<<z<<endl;
        return false;
    }
};
void report(int k){
    cout<<k<<" fixed extras: cases="<<cases<<" masks="<<retained<<" peak="<<peak
        <<" nodes="<<nodes<<" choices="<<selected<<endl;
    peak=retained=nodes=selected=cases=0;
}
int main(){
    if(!Grid(2048,1,31).pass())return 1;
    report(0);
    Grid g(4096,1,512);
    for(int x=1;x<=384;x++)if(!g.pass(x))return 2;
    report(1);
    for(int x=1;x<=384;x++)for(int y=x;y<=512;y++)if(!g.pass(x,y))return 3;
    report(2);
    Grid p(2048,0,255);
    for(int x=1;x<=255;x++)for(int y=x;y<=255;y++)for(int z=y;z<=255;z++)
        if(!p.pass(x,y,z))return 4;
    report(3);
}
