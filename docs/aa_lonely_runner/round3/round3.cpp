// c++ -O3 -std=c++17 round3.cpp -o round3 && ./round3
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>
using namespace std;
using Mask=uint32_t;
using Table=vector<Mask>;
int sizeOf(Mask m){return __builtin_popcount(m);}
long long nodes=0, choices=0, kept=0, centers=0;
int peak=0;
bool hit(const Table& t,Mask chosen,int budget){
    ++nodes;
    Mask used=0,first=0;
    int bound=0;
    for(Mask m:t) if(!(chosen&m)){
        if(!m || !budget) return false;
        if(!first) first=m;
        if(!(used&m)){
            used|=m;
            if(++bound>budget)return false;
        }
    }
    if(!first){
        cout<<"hitting set:";
        for(int i=0;i<31;i++)if(chosen&(Mask(1)<<i))cout<<" "<<i+1;
        cout<<endl;
        return true;
    }
    ++choices;
    for(;first;first&=first-1)
        if(hit(t,chosen|(first&-first),budget-1))return true;
    return false;
}
int dist(int a,int v,int d){
    int r=a*v%d;
    return min(r,d-r);
}
Table base(int d,int radius){
    Table t(d/2+1);
    for(int a=0;a<=d/2;a++) for(int v=1;v<=31;v++)
        if(dist(a,v,d)<d/16+radius*v)t[a]|=Mask(1)<<(v-1);
    return t;
}
bool covers(const Table& b,int x,int y,int radius,int budget=13){
    const int d=2*(int(b.size())-1);
    Table t;
    for(int a=0;a<=d/2;a++){
        if(x && dist(a,x,d)<d/16+radius*x)continue;
        if(y && dist(a,y,d)<d/16+radius*y)continue;
        ++centers;
        t.push_back(b[a]);
    }
    sort(t.begin(),t.end(),[](Mask a,Mask b){
        return sizeOf(a)!=sizeOf(b)?sizeOf(a)<sizeOf(b):a<b;
    });
    t.erase(unique(t.begin(),t.end()),t.end());
    Table reduced;
    for(Mask m:t){
        bool needed=true;
        for(Mask u:reduced) if((u&m)==u){needed=false;break;}
        if(needed)reduced.push_back(m);
    }
    kept+=reduced.size(); peak=max(peak,int(reduced.size()));
    return !hit(reduced,0,budget);
}
void report(const char* name){
    cout<<name<<" centers="<<centers<<" retained="<<kept<<" peak="<<peak
        <<" nodes="<<nodes<<" choices="<<choices<<endl;
    centers=kept=nodes=choices=peak=0;
}
int main(){
    auto wide=base(1024,1);
    if(covers(wide,0,0,1,14))return 1;
    report("negative control");
    if(covers(wide,0,0,1))return 2;
    report("13-speed control");
    if(!covers(base(2048,1),0,0,1))return 5;
    report("both large");
    auto narrow=base(4096,1);
    for(int x=1;x<=256;x++) if(!covers(narrow,x,0,1)){
        cerr<<"interval failed "<<x<<endl;return 3;
    }
    report("one large");
    auto point=base(2048,0);
    for(int y=1;y<=255;y++)for(int x=1;x<=y;x++) if(!covers(point,x,y,0)){
        cerr<<"point failed "<<x<<" "<<y<<endl;return 4;
    }
    report("both small");
}
