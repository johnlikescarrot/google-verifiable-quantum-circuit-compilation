// Flip-graph search for low-rank bilinear formulas of GF(2^n) multiplication over GF(2).
// A term (a,b,c) means: z ^= c * (<a,x> AND <b,y>). Rank = number of ANDs. Moves preserve the tensor exactly.
// usage: flip N POLY SEED(school|file) THREADS SECONDS PLATEAU MARGIN OUTDIR [TARGET]
#include <bits/stdc++.h>
#include <thread>
#include <mutex>
#include <atomic>
using namespace std; typedef uint32_t u32; typedef uint64_t u64;
const int MAXR=900; int N; u32 POLY; vector<u32> T; // T[i*N+j] = e_i*e_j
u32 gmul(u32 a,u32 b){u64 r=0,x=a;for(int i=0;i<N;i++){if((b>>i)&1)r^=x<<0;x<<=1;if((x>>N)&1)x^=POLY;}return (u32)r;}
struct S{int r;u32 f[3][MAXR];};
bool verify(const S&s){vector<u32> R(N*N,0);for(int t=0;t<s.r;t++)for(int i=0;i<N;i++)if((s.f[0][t]>>i)&1)for(int j=0;j<N;j++)if((s.f[1][t]>>j)&1)R[i*N+j]^=s.f[2][t];return R==T;}
struct Rng{u64 s;u32 operator()(u32 m){s^=s>>12;s^=s<<25;s^=s>>27;return (u32)(((s*2685821657736338717ULL)>>32)*(u64)m>>32);}};
inline void rm(S&s,int t){s.r--;for(int p=0;p<3;p++)s.f[p][t]=s.f[p][s.r];}
// remove zero terms and merge any pair agreeing in at least two positions, to a fixed point
void cleanup(S&s){bool ch=true;while(ch){ch=false;for(int t=0;t<s.r;t++)if(!s.f[0][t]||!s.f[1][t]||!s.f[2][t]){rm(s,t);ch=true;t--;}
 for(int i=0;i<s.r&&!ch;i++)for(int j=i+1;j<s.r&&!ch;j++){int e0=s.f[0][i]==s.f[0][j],e1=s.f[1][i]==s.f[1][j],e2=s.f[2][i]==s.f[2][j];int c=e0+e1+e2;
  if(c==3){rm(s,j);rm(s,i);ch=true;}else if(c==2){int p=!e0?0:(!e1?1:2);s.f[p][i]^=s.f[p][j];rm(s,j);ch=true;}}}}
inline bool touches(const S&s,int t){if(!s.f[0][t]||!s.f[1][t]||!s.f[2][t])return true;for(int k=0;k<s.r;k++)if(k!=t){int c=(s.f[0][k]==s.f[0][t])+(s.f[1][k]==s.f[1][t])+(s.f[2][k]==s.f[2][t]);if(c>=2)return true;}return false;}
mutex M; S gbest; atomic<int> gr; string OUT; u64 wrote=0; atomic<u64> totalsteps{0};
void publish(const S&s,int th,u64 st){lock_guard<mutex> l(M);if(s.r>=gbest.r)return;if(!verify(s)){fprintf(stderr,"VERIFY FAILED thread %d\n",th);exit(3);}gbest=s;gr=s.r;
 char nm[300];snprintf(nm,300,"%s/best_n%d_r%d.txt",OUT.c_str(),N,s.r);FILE*f=fopen(nm,"w");fprintf(f,"%d %u %d\n",N,POLY,s.r);for(int t=0;t<s.r;t++)fprintf(f,"%u %u %u\n",s.f[0][t],s.f[1][t],s.f[2][t]);fclose(f);
 printf("NEW BEST n=%d rank=%d thread=%d steps=%llu\n",N,s.r,th,(unsigned long long)st);fflush(stdout);}
int main(int c,char**v){N=atoi(v[1]);POLY=strtoul(v[2],0,0);string seed=v[3];int TH=atoi(v[4]);double SEC=atof(v[5]);u64 PL=strtoull(v[6],0,10);int MARGIN=atoi(v[7]);OUT=v[8];int TARGET=c>9?atoi(v[9]):0;
 T.resize(N*N);for(int i=0;i<N;i++)for(int j=0;j<N;j++)T[i*N+j]=gmul(1u<<i,1u<<j);
 S s0;s0.r=0;if(seed=="school"){for(int i=0;i<N;i++)for(int j=0;j<N;j++){s0.f[0][s0.r]=1u<<i;s0.f[1][s0.r]=1u<<j;s0.f[2][s0.r]=T[i*N+j];s0.r++;}}
 else{FILE*f=fopen(seed.c_str(),"r");int a,r;u32 b;if(fscanf(f,"%d %u %d",&a,&b,&r)!=3)return 2;s0.r=r;for(int t=0;t<r;t++)if(fscanf(f,"%u %u %u",&s0.f[0][t],&s0.f[1][t],&s0.f[2][t])!=3)return 2;fclose(f);}
 cleanup(s0);if(!verify(s0)){puts("seed does not match the tensor");return 2;}printf("seed rank %d verified\n",s0.r);fflush(stdout);gbest=s0;gbest.r=s0.r+1;publish(s0,-1,0);
 auto t0=chrono::steady_clock::now();atomic<bool> stop{false};vector<thread> ths;
 for(int th=0;th<TH;th++)ths.emplace_back([&,th]{Rng R{0x9E3779B97F4A7C15ULL*(u64)(th+1)^(u64)chrono::high_resolution_clock::now().time_since_epoch().count()};for(int i=0;i<16;i++)R(2);
  S s=s0,snap=s0;int myb=s.r;u64 st=0,last=0;
  while(!stop){st++;if((st&0xFFFFF)==0){totalsteps+=0x100000;if(chrono::duration<double>(chrono::steady_clock::now()-t0).count()>SEC||(TARGET&&gr<=TARGET)){stop=true;break;}
    if(gr<myb){lock_guard<mutex> l(M);snap=gbest;myb=gbest.r;s=snap;last=st;}}
   int i=R(s.r),p=R(3);u32 val=s.f[p][i];int j=-1,cnt=0;for(int k=0;k<s.r;k++)if(k!=i&&s.f[p][k]==val){cnt++;if(R(cnt)==0)j=k;}
   if(j>=0){int q=(p+1+R(2))%3,o=3-p-q;s.f[q][i]^=s.f[q][j];s.f[o][j]^=s.f[o][i];
    if(touches(s,i)||touches(s,j)){int b=s.r;cleanup(s);if(s.r<b){if(s.r<myb){myb=s.r;snap=s;last=st;if(s.r<gr)publish(s,th,st);}}}}
   if(st-last>PL){last=st;if(s.r>=myb+MARGIN){s=snap;}else{ // plus transition
     int a=R(s.r),b=R(s.r);if(a!=b&&s.f[0][a]!=s.f[0][b]&&s.f[1][a]!=s.f[1][b]&&s.f[2][a]!=s.f[2][b]&&s.r+1<MAXR){int P[3]={0,1,2};for(int x=2;x>0;x--){int y=R(x+1);swap(P[x],P[y]);}int A=P[0],B=P[1],C=P[2];
      u32 a1=s.f[A][a],b1=s.f[B][a],c1=s.f[C][a],a2=s.f[A][b],b2=s.f[B][b],c2=s.f[C][b];
      s.f[A][a]=a1;s.f[B][a]=b1^b2;s.f[C][a]=c1; s.f[A][b]=a1;s.f[B][b]=b2;s.f[C][b]=c1^c2; int n=s.r++;s.f[A][n]=a1^a2;s.f[B][n]=b2;s.f[C][n]=c2;cleanup(s);}}}
  }});
 for(auto&t:ths)t.join();double el=chrono::duration<double>(chrono::steady_clock::now()-t0).count();printf("done n=%d best rank=%d elapsed %.1fs steps/s/thread %.2e\n",N,(int)gr,el,(double)totalsteps/el/TH);return 0;}
