// Full circle, closed arcs. Reuse a subfamily whenever its obstruction number exceeds 12.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <map>
#include <unordered_set>
#include <vector>
using namespace std;
using W=uint32_t;
using B=uint64_t;
using Rows=vector<W>;
long long reused=0,checks=0,expanded=0;
bool possible(const Rows& rows,W chosen,W allowed,int left){
    W packed=0, branch=0;
    int limit=left, best=32;
    for(W r:rows)if(!(r&chosen)){
        W m=r&allowed;
        if(!m || left==0)return false;
        if(!(packed&m)){
            packed|=m;
            if(--limit<0)return false;
        }
        int c=__builtin_popcount(m);
        if(c<best){best=c;branch=m;}
    }
    if(!branch)return true;
    while(branch){
        W v=branch&-branch;
        branch-=v;allowed-=v;
        if(possible(rows,chosen|v,allowed,left-1))return true;
    }
    return false;
}
struct Grid{
    int d;
    vector<vector<unsigned char>> safe;
    Rows masks;
    vector<vector<int>> centers;
    unordered_set<B> memo;
    Grid(int D,int radius,int cap):d(D),safe(cap+1,vector<unsigned char>(D+1)){
        Rows f(d+1);
        for(int a=0;a<=d;a++)safe[0][a]=1;
        for(int v=1;v<=cap;v++){
            for(int k=0;k<v;k++){
                int lo=((16*k+1)*d+16*v-1)/(16*v)+radius;
                int hi=((16*k+15)*d)/(16*v)-radius;
                for(int a=lo;a<=hi;a++)safe[v][a]=1;
            }
            if(v<=31)for(int a=0;a<=d;a++)if(!safe[v][a])f[a]|=W(1)<<(31-v);
        }
        map<pair<int,W>, vector<int>> groups;
        for(int a=0;a<=d;a++)groups[{__builtin_popcount(f[a]),f[a]}].push_back(a);
        for(auto& item:groups){
            centers.push_back(item.second);
            masks.push_back(item.first.second);
        }

        // Put a disjoint collection first, then masks touching the least used speeds.
        int count[31]={};
        auto cost=[&](W m){
            int score=0;
            for(;m;m&=m-1)score+=count[__builtin_ctz(m)]+1;
            return score;
        };
        for(size_t i=0;i<64&&i<masks.size();i++){
            size_t best=i;
            for(size_t j=i+1;j<masks.size();j++)
                if(cost(masks[j])<cost(masks[best]))best=j;
            swap(masks[i],masks[best]);swap(centers[i],centers[best]);
            for(W b=masks[i];b;b&=b-1)count[__builtin_ctz(b)]++;
        }
    }
    bool group(int x,int y,int lo,int hi){
        // Each of the first 64 masks contributes one bit per z.
        // Build flags only for the z range actually requested.
        array<B,256> signature{};
        for(size_t i=0;i<64 && i<masks.size();++i){
            for(int a:centers[i])if(safe[x][a]&&safe[y][a]){
                for(int z=lo;z<=hi;z++)if(safe[z][a])signature[z]|=B(1)<<i;
            }
        }
        for(int z=lo;z<=hi;z++){
            ++checks;
            B s=signature[z];
            if(memo.count(s)){++reused;continue;}
            Rows rows;
            for(B b=s;b;b&=b-1)rows.push_back(masks[__builtin_ctzll(b)]);
            if(!possible(rows,0,0x7fffffff,12)){
                memo.insert(s);
                continue;
            }
            ++expanded;
            for(size_t i=64;i<masks.size();i++)
                for(int a:centers[i])if(safe[x][a]&&safe[y][a]&&safe[z][a]){
                    rows.push_back(masks[i]);break;
                }
            if(possible(rows,0,0x7fffffff,12)){
                cout<<"miss "<<x<<" "<<y<<" "<<z<<endl;
                return false;
            }
        }
        return true;
    }
};
void report(){
    cout<<"cumulative checks="<<checks<<" reused="<<reused<<" expanded="<<expanded<<endl;
}
int main(){
    if(!Grid(2048,1,31).group(0,0,0,0))return 1;
    Grid arcs(4096,1,512), points(2048,0,255);
    for(int i=1;i<=384;i++){
        if(!arcs.group(i,0,0,0))return 2;
        for(int j=i;j<=512;j++)if(!arcs.group(i,j,0,0))return 3;
    }
    report();
    for(int i=1;i<=255;i++)for(int j=i;j<=255;j++)
        if(!points.group(i,j,j,255))return 4;
    report();
}
