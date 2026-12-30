// Recheck the interval decisions independently on the full circle.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <string>
#include <vector>
using namespace std;
using U=uint32_t;
using V=uint64_t;
struct Family{
    V a[8]={};
    void add(int i){a[i/64]|=V(1)<<(i%64);}
    void remove(const Family& f){for(int j=0;j<8;j++)a[j]&=~f.a[j];}
    int first()const{
        for(int j=0;j<8;j++)if(a[j])return j*64+__builtin_ctzll(a[j]);
        return -1;
    }
};
struct Table{
    vector<vector<unsigned char>> ok;
    vector<vector<int>> centers;
    vector<U> masks;
    Family blocked[31],cross[512];
    Table(int length){
        int d=length?8*length:2048, r=length?4:0;
        ok.assign(1025,vector<unsigned char>(d+1));
        vector<U> mask(d+1);
        for(int v=1;v<=1024;v++){
            for(int p=0;p<v;p++){
                int lo=((16*p+1)*d+16*v-1)/(16*v)+r;
                int hi=((16*p+15)*d)/(16*v)-r;
                for(int i=lo;i<=hi;i++)ok[v][i]=1;
            }
            if(v<=31)for(int i=0;i<=d;i++)if(!ok[v][i])mask[i]|=U(1)<<(31-v);
        }
        map<pair<int,U>,vector<int>> grouped;
        for(int i=0;i<=d;i++)grouped[{__builtin_popcount(mask[i]),mask[i]}].push_back(i);
        if(grouped.size()>512)abort();
        for(auto& e:grouped){
            U m=e.first.second;
            for(U b=m;b;b&=b-1)blocked[__builtin_ctz(b)].add(masks.size());
            masks.push_back(m);
            centers.push_back(move(e.second));
        }
        for(int i=0;i<int(masks.size());i++)
            for(int j=0;j<int(masks.size());j++)
                if(masks[i]&masks[j])cross[i].add(j);
    }
    // Try every member of the first uncovered set; no excluded columns.
    bool hits(Family f,int k)const{
        int at=f.first();
        if(at<0)return true;
        if(k==0)return false;
        int budget=k;
        Family pack=f;
        for(int j=at;j>=0;j=pack.first()){
            if(!masks[j]||--budget<0)return false;
            pack.remove(cross[j]);
        }
        for(U b=masks[at];b;b&=b-1){
            Family next=f;
            next.remove(blocked[__builtin_ctz(b)]);
            if(hits(next,k-1))return true;
        }
        return false;
    }
    bool verify(const vector<int>& prefix)const{
        Family f;
        for(int i=0;i<int(masks.size());i++){
            for(int a:centers[i]){
                bool valid=true;
                for(int v:prefix)if(!ok[v][a]){valid=false;break;}
                if(valid){f.add(i);break;}
            }
        }
        return !hits(f,10);
    }
};
vector<Table> tables;
int lengths[]={384,512,640,768,1024,2048,0};
using Stats=array<array<long long,7>,6>;
Stats total{};
void check(ifstream& in, vector<int>& p,Stats& s){
    int k=p.size(), i=k==5?6:in.get()-'0';
    if(i<0||i>=7||(i==6&&k!=5)||!tables[i].verify(p)){
        cerr<<"invalid certificate"<<endl;exit(1);
    }
    ++s[k][i];
    if(k==5)return;
    for(int v=p.back()+1;;v++){
        int m=5-k;
        if(m==1 ? 8*v>=lengths[i] : 8*v>m*lengths[i])break;
        if(v>1024)abort();
        p.push_back(v);
        check(in,p,s);
        p.pop_back();
    }
}
int main(){
    for(int d:lengths)tables.emplace_back(d);
    if(!tables.front().verify({}))return 1;
    total[0][0]=1;
    #pragma omp parallel for schedule(dynamic)
    for(int x=32;x<=5*lengths[0]/4;x++){
        Stats s{};
        ifstream in("prefix-"+to_string(x)+".txt");
        vector<int> p{x};
        check(in,p,s);
        if(in.get()!=EOF||in.bad())abort();
        #pragma omp critical
        for(int k=0;k<=5;k++)for(int i=0;i<=6;i++)total[k][i]+=s[k][i];
    }
    for(int k=0;k<=5;k++){
        cout<<k;for(auto v:total[k])cout<<" "<<v;cout<<endl;
    }
}
