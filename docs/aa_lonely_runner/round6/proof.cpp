// g++ -O3 -march=native -std=c++17 -fopenmp proof.cpp -o proof
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <vector>
#include <cstdlib>
#include <fstream>
#include <string>
using namespace std;
using B=uint64_t;
using M=uint32_t;
using Input=array<int,5>;
struct Counts{
    long long nodes=0, choices=0, tested=0, peak=0, accepted[6][7]={};
};
thread_local Counts c;
thread_local ofstream cert;
// A bit denotes one distinct base obstruction set. Its index is local to the grid.
struct Grid{
    int d,r;
    vector<M> masks;
    vector<vector<B>> safe;
    struct Set{
        B w[8]={};
        inline void drop(const Set& a){
            for(int i=0;i<8;i++)w[i]&=~a.w[i];
        }
        inline int first()const{
            for(int i=0;i<8;i++)if(w[i])return i*64+__builtin_ctzll(w[i]);
            return -1;
        }
    };
    Set cover[31],overlap[512];
    vector<pair<int,int>> spans;
    Grid(int D,int R):d(D),r(R){
        vector<pair<M,int>> list;
        for(int a=0;a<=d/2;a++){
            M m=0;
            for(int v=1;v<=31;v++)if(!ok(v,a))m|=M(1)<<(v-1);
            list.push_back({m,a});
        }
        sort(list.begin(),list.end(),[](auto x,auto y){
            int u=__builtin_popcount(x.first),v=__builtin_popcount(y.first);
            return u==v?x<y:u<v;
        });
        for(int j=0;j<int(list.size());j++){
            M m=list[j].first;
            if(!j||m!=list[j-1].first){
                int i=masks.size();
                if(i>=512){cerr<<"capacity "<<D<<endl;abort();}
                for(M b=m;b;b&=b-1)cover[__builtin_ctz(b)].w[i/64]|=B(1)<<(i%64);
                masks.push_back(m);
                spans.push_back({j,j});
            }
            spans.back().second=j+1;
        }
        for(int i=0;i<int(masks.size());i++)
            for(int j=0;j<int(masks.size());j++)if(masks[i]&masks[j])
                overlap[i].w[j/64]|=B(1)<<(j%64);
        safe.assign(1025,vector<B>((list.size()+63)/64));
        for(int v=0;v<=1024;v++)for(int j=0;j<int(list.size());j++)
            if(!v||ok(v,list[j].second))safe[v][j/64]|=B(1)<<(j%64);
    }
    bool ok(int v,int a)const{
        int b=a*v%d;
        return min(b,d-b)>=d/16+v*r;
    }

    bool hit(const Set& rows,M allowed,int left)const{
        ++c.nodes;
        int i=rows.first();
        if(i<0)return true;
        if(!left)return false;
        M branch=masks[i]&allowed;
        int best=__builtin_popcount(branch);
        Set pack=rows;
        int limit=left;
        do{
            if(--limit<0)return false;
            M m=masks[i]&allowed;
            if(!m)return false;
            int n=__builtin_popcount(m);
            if(n<best){best=n;branch=m;}
            pack.drop(overlap[i]);
            i=pack.first();
        }while(i>=0);
        ++c.choices;
        while(branch){
            M bit=branch&-branch;
            branch-=bit;
            allowed-=bit;
            Set next=rows;
            next.drop(cover[__builtin_ctz(bit)]);
            if(hit(next,allowed,left-1))return true;
        }
        return false;
    }
    bool pass(const Input& a)const{
        ++c.tested;
        const auto &v=safe[a[0]],&w=safe[a[1]],&x=safe[a[2]],&y=safe[a[3]],&z=safe[a[4]];
        Set seen;
        size_t i=0;
        for(size_t j=0;j<v.size();j++){
            B b=v[j]&w[j]&x[j]&y[j]&z[j];
            while(b){
                int p=64*j+__builtin_ctzll(b);
                while(spans[i].second<=p)i++;
                seen.w[i/64]|=B(1)<<(i%64);
                int last=spans[i].second-64*j;
                if(last>=64)break;
                b&=(~B(0)<<last);
            }
        }
        int n=0;
        for(B b:seen.w)n+=__builtin_popcountll(b);
        c.peak=max(c.peak,(long long)n);
        return !hit(seen,0x7fffffff,10);
    }
};
const int denom[]={384,512,640,768,1024,2048,0};
vector<Grid> grids;
void visit(Input a,int k){
    int prev=k?a[k-1]:31;
    for(int i=k==5?6:0;i<(k==5?7:6);i++){
        int D=denom[i];
        if(k>0 && k<5 && i<5 && (5-k)*denom[i+1] <= 8*prev+(k==4?8:0))continue;
        if(k<5&&prev>D*3/5)continue;
        if(!grids[i].pass(a))continue;
        if(k<5)cert.put(char(48+i));
        ++c.accepted[k][i];
        if(k==5)return;
        int last=k==0?5*D/4:(5-k)*D/8-(k==4);
        if(last>1024){cerr<<"capacity"<<endl;exit(2);}
        for(int v=prev+1;v<=last;v++){
            a[k]=v;
            visit(a,k+1);
        }
        return;
    }
    cerr<<"failed "<<k;for(int v:a)cerr<<" "<<v;cerr<<endl;exit(1);
}
int main(){
    for(int d:denom){
        grids.emplace_back(d?8*d:2048,d?4:0);
        cout<<"grid "<<d<<" masks "<<grids.back().masks.size()<<endl;
    }
    if(!grids[0].pass({}))return 1;
    c.accepted[0][0]=1;
    Counts total;
    #pragma omp parallel
    {
        #pragma omp for schedule(dynamic)
        for(int v=32;v<=480;v++){
            cert.open("prefix-"+to_string(v)+".txt");
            visit({v,0,0,0,0},1);
            cert.close();
            if(!cert)abort();
            if(v%10==0)cerr<<v<<endl;
        }
        #pragma omp critical
        {
            total.nodes+=c.nodes;total.tested+=c.tested;
            total.choices+=c.choices;total.peak=max(total.peak,c.peak);
            for(int k=0;k<=5;k++)for(int i=0;i<=6;i++)total.accepted[k][i]+=c.accepted[k][i];
        }
    }
    for(int k=0;k<=5;k++){
        cout<<k;for(auto x:total.accepted[k])cout<<" "<<x;cout<<endl;
    }
    cout<<"tested "<<total.tested<<" nodes "<<total.nodes
        <<" choices "<<total.choices<<" peak "<<total.peak<<endl;
}
