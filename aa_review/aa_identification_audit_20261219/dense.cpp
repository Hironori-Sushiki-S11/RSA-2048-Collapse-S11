// Streaming finite-corpus test. Generate actual decimal files, then read twice.
#include <iostream>
#include <fstream>
#include <random>
#include <set>
#include <array>
#include <chrono>
#include <filesystem>
#include <cstdio>
using namespace std;
using Clock=chrono::steady_clock;
constexpr int M=3*5*7*11*13*17*19*23;
constexpr int D=100000001;
using Row=array<int,9>;
int main(int argc,char** argv){
 if(argc!=2)return 1;
 mt19937_64 rng(stoull(argv[1]));
 auto t=Clock::now();
 auto lap=[&](){auto end=Clock::now();double s=chrono::duration<double>(end-t).count();t=end;return s;};
 if(!filesystem::create_directory("dense_tmp"))return 2;
 auto path=[](int i){return "dense_tmp/"+to_string(i);};
 string buf(1000000,'0');
 for(int i=0;i<24;i+=2){
   ofstream a(path(i)),b(path(i+1));
   for(int left=D-9;left>0;){
     int n=min(left,(int)buf.size());
     for(int j=0;j<n;j++)buf[j]='0'+rng()%10;
     if(left==D-9)buf[0]='1'+rng()%9;
     a.write(buf.data(),n);b.write(buf.data(),n);left-=n;
   }
   int x=rng()%500000000;
   for(auto f:{&a,&b}){
     char s[16];snprintf(s,sizeof(s),"%09d",x);*f<<s;f->close();if(!*f)return 3;
     x+=M*(1+rng()%4);
   }
 }
 cout<<"generation_write_s "<<lap()<<endl;
 int axes[]={3,5,7,11,13,17,19,23,29};
 Row rows[24]={};
 for(int pass=0;pass<2;pass++){
   set<Row> initial,finals;
   for(int i=0;i<24;i++){
     ifstream f(path(i));long long r=0;int count=0;
     while(f.read(buf.data(),buf.size())||f.gcount()){
       int n=f.gcount();count+=n;
       if(pass==0){
         int j=0;
         for(;j+8<=n;j+=8){
           int x=0;for(int h=0;h<8;h++)x=x*10+buf[j+h]-48;
           r=(r*100000000+x)%(M*29LL);
         }
         for(;j<n;j++)r=(r*10+buf[j]-48)%(M*29LL);
       }else for(int j=0;j<n;j++)r=(r*10+buf[j]-48)%(M*29LL);
     }
     if(count!=D)return 4;
     Row v={};for(int j=0;j<8;j++)v[j]=r%axes[j];initial.insert(v);
     v[8]=r%29;finals.insert(v);
     if(pass && rows[i]!=v)return 5;
     rows[i]=v;
   }
   cout<<"pass "<<pass<<" digits_per_item "<<D<<" initial "<<initial.size()<<" final "<<finals.size()<<" read_compute_s "<<lap()<<endl;
 }
 for(auto &v:rows){for(int x:v)cout<<x<<" ";cout<<endl;}
 for(int i=0;i<24;i++)filesystem::remove(path(i));
 filesystem::remove("dense_tmp");
}
