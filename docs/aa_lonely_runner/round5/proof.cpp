// c++ -O3 -std=c++17 -fopenmp proof.cpp -o proof && ./proof
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>
#include <tuple>
using namespace std;
using M=uint32_t;
using List=vector<M>;
thread_local long long nodes=0, selected=0, cases=0, retained=0;
thread_local size_t peak=0;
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
    bool pass(int x=0,int y=0,int z=0,int w=0) const{
        List rows;
        rows.reserve(512);
        for(auto [m,a]:pool){
            if(!rows.empty() && rows.back()==m)continue;
            if(safe[x][a]&&safe[y][a]&&safe[z][a]&&safe[w][a])rows.push_back(m);
        }
        ++cases;retained+=rows.size();peak=max(peak,rows.size());
        if(!hit(rows,0,11))return true;
        return false;
    }
};
void report(int k){
    cout<<k<<" fixed extras: cases="<<cases<<" masks="<<retained<<" peak="<<peak
        <<" nodes="<<nodes<<" choices="<<selected<<endl;
    peak=retained=nodes=selected=cases=0;
}
#include <array>
#include <cstdlib>
using namespace std;
const Grid broad(4096,4,256), narrow(4096,2,512), fine(8192,2,1024), point(2048,0,1024);
const Grid* windows[]={&broad,&narrow,&fine,&point};
long long stats[5][4]={};
long long totalNodes=0,totalChoices=0,totalCases=0,totalRetained=0;
size_t maxPeak=0;
void visit(int k,array<int,4> input){
    int prev=input[k-1];
    for(int i=k==4?3:0;i<(k==4?4:3);i++){
        const auto& g=*windows[i];
        if(prev>=int(g.safe.size()))continue;
        if(!g.pass(input[0],input[1],input[2],input[3]))continue;
        #pragma omp atomic
        ++stats[k][i];
        if(k==4)return;
        int threshold=(4-k)*(64<<i)+(k==3?0:1);
        for(int v=prev+1;v<threshold;v++){
            input[k]=v;
            visit(k+1,input);
        }
        return;
    }
    cerr<<"unresolved "<<input[0]<<" "<<input[1]<<" "<<input[2]<<" "<<input[3]<<endl;
    exit(1);
}
int main(){
    if(!broad.pass())return 1;
    stats[0][0]=1;
    #pragma omp parallel
    {
        #pragma omp for schedule(dynamic)
        for(int x=32;x<=256;x++)visit(1,{x,0,0,0});
        #pragma omp critical
        {
            totalNodes+=nodes;totalChoices+=selected;totalCases+=cases;
            totalRetained+=retained;maxPeak=max(maxPeak,peak);
        }
    }
    for(int k=0;k<=4;k++){
        cout<<"fixed "<<k;
        for(auto c:stats[k])cout<<" "<<c;
        cout<<endl;
    }
    cout<<"checks "<<totalCases<<" nodes "<<totalNodes<<" choices "<<totalChoices
        <<" masks "<<totalRetained<<" peak "<<maxPeak<<endl;
}
