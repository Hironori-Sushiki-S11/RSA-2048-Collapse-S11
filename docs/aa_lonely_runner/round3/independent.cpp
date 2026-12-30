// Independent check: generate safe closed arcs, no remainder-distance test.
#include <algorithm>
#include <iostream>
#include <vector>
#include <cstdint>
using namespace std;
using Word=uint32_t;
using Rows=vector<Word>;
struct Grid {
    int d;
    vector<vector<bool>> safe;
    Rows forbidden;
    Grid(int denominator,int radius):d(denominator),safe(257,vector<bool>(d+1)),forbidden(d+1){
        // A center a/d is safe throughout its radius iff some k satisfies
        // (16k+1)d <= 16v(a-radius) <= 16v(a+radius) <= (16k+15)d.
        for(int v=1;v<=256;v++){
            for(int k=0;k<v;k++){
                int first=((16*k+1)*d+16*v-1)/(16*v)+radius;
                int last=((16*k+15)*d)/(16*v)-radius;
                for(int a=first;a<=last;a++)safe[v][a]=true;
            }
            if(v<=31)for(int a=0;a<=d;a++)
                if(!safe[v][a])forbidden[a]|=Word(1)<<(31-v);
        }
    }
    // Partition by the first selected member of a smallest remaining row.
    static bool possible(const Rows& rows,int left,Word allowed){
        if(rows.empty())return true;
        if(left==0)return false;
        Word packed=0; int available=left;
        int minimum=32;
        Word branch=0;
        for(auto r:rows){
            if(!(r&allowed&packed)){packed|=r&allowed;if(--available<0)return false;}
            int count=__builtin_popcount(r&allowed);
            if(count==0)return false;
            if(count<minimum){minimum=count;branch=r&allowed;}
        }
        while(branch){
            Word bit=branch&-branch;
            branch-=bit;
            allowed^=bit;
            Rows next;
            for(auto r:rows)if(!(r&bit))next.push_back(r);
            if(possible(next,left-1,allowed))return true;
        }
        return false;
    }
    bool verify(int x,int y)const{
        Rows rows;
        for(int a=0;a<=d;a++){
            if((x&&!safe[x][a])||(y&&!safe[y][a]))continue;
            rows.push_back(forbidden[a]);
        }
        sort(rows.begin(),rows.end());
        rows.erase(unique(rows.begin(),rows.end()),rows.end());
        stable_sort(rows.begin(),rows.end(),[](Word a,Word b){return __builtin_popcount(a)<__builtin_popcount(b);});
        return !possible(rows,13,0x7fffffffu);
    }
};
int main(){
    if(Grid(1024,1).verify(0,0))return 1;
    if(!Grid(2048,1).verify(0,0))return 2;
    cout<<"control and large passed"<<endl;
    Grid mid(4096,1),small(2048,0);
    for(int v=1;v<=256;v++)if(!mid.verify(v,0))return 3;
    cout<<"256 passed"<<endl;
    for(int i=1;i<=255;i++){
        for(int j=i;j<=255;j++)if(!small.verify(i,j))return 4;
    }
    cout<<"32640 passed"<<endl;
}
