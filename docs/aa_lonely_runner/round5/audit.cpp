// Full circle, closed arcs. Reuse a subfamily whenever its obstruction number exceeds 11.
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

    bool pass(array<int,4> input){
        ++checks;
        B sig=0;
        auto survives=[&](int i){
            for(int a:centers[i]){
                if(safe[input[0]][a]&&safe[input[1]][a]&&safe[input[2]][a]&&safe[input[3]][a])return true;
            }
            return false;
        };
        for(int i=0;i<64;i++)if(survives(i))sig|=B(1)<<i;
        if(memo.count(sig)){++reused;return true;}
        Rows rows;
        rows.reserve(masks.size());
        for(B b=sig;b;b&=b-1)rows.push_back(masks[__builtin_ctzll(b)]);
        if(!possible(rows,0,0x7fffffff,11)){
            if(memo.size()<4000000)memo.insert(sig);
            return true;
        }
        ++expanded;
        for(int i=64;i<int(masks.size());i++)if(survives(i))rows.push_back(masks[i]);
        return !possible(rows,0,0x7fffffff,11);
    }
};
#include <array>
#include <fstream>
Grid broad(4096,4,256), narrow(4096,2,512), fine(8192,2,1024), point(2048,0,1024);
Grid* windows[]={&broad,&narrow,&fine,&point};
long long stats[5][4]={};
array<int,4> input{};
ofstream logdata("audit-tree.txt");
bool visit(int k,int start){
    for(int i=(k==4?3:0);i<(k==4?4:3);i++){
        auto& g=*windows[i];
        if(k && input[k-1]>=int(g.safe.size()))continue;
        if(!g.pass(input))continue;
        ++stats[k][i];
        if(k==4)return true;
        logdata<<k<<" "<<input[0]<<" "<<input[1]<<" "<<input[2]<<" "<<i<<"\n";
        int threshold=(4-k)*(64<<i)+(k==3?0:1);
        for(int v=start;v<threshold;v++){
            input[k]=v;
            if(!visit(k+1,v+1))return false;
            input[k]=0;
        }
        return true;
    }
    cerr<<"failed "<<k<<" "<<input[0]<<" "<<input[1]<<" "<<input[2]<<" "<<input[3]<<endl; return false;
}
int main(){
    if(!visit(0,32))return 1;
    for(int k=0;k<=4;k++){
        cout<<"fixed "<<k;
        for(auto c:stats[k])cout<<" "<<c;
        cout<<endl;
    }
    cout<<"checks "<<checks<<" reused "<<reused<<" expanded "<<expanded<<endl;
}
