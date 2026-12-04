// Flip-graph search for the bilinear rank of the shared-scalar block
//   (q, v_1..v_k) -> (q*v_1, ..., q*v_k)   over GF(2), q and v_i in GF(2^N).
// A term (a,b,c): z ^= c * (<a,q> AND <b,v>). a has N bits, b and c have N*K bits. Moves preserve the tensor exactly.
// usage: flipmod N K BASESEED THREADS SECONDS PLATEAU MARGIN OUTDIR [TARGET]
// BASESEED = rank decomposition of one GF(2^N) product ("n poly r" then "a b c" lines). Seed = K disjoint copies.
#include <bits/stdc++.h>
#include <thread>
#include <mutex>
#include <atomic>
using namespace std; typedef uint32_t u32; typedef uint64_t u64;
const int MAXR=1500; int N,K,NK; struct S{int r;u64 f[3][MAXR];}; vector<u64> TGT; // tensor as bit array over (i,j,l)
static inline size_t idx(int i,int j,int l){return ((size_t)i*NK+j)*NK+l;}
void tensor(const S&s,vector<u64>&R){R.assign((N*NK*NK+63)/64+1,0);for(int t=0;t<s.r;t++)for(int i=0;i<N;i++)if((s.f[0][t]>>i)&1)for(int j=0;j<NK;j++)if((s.f[1][t]>>j)&1)for(int l=0;l<NK;l++)if((s.f[2][t]>>l)&1){size_t b=idx(i,j,l);R[b>>6]^=1ULL<<(b&63);}}
bool verify(const S&s){vector<u64> R;tensor(s,R);return R==TGT;}
struct Rng{u64 s;u32 operator()(u32 m){s^=s>>12;s^=s<<25;s^=s>>27;return (u32)(((s*2685821657736338717ULL)>>32)*(u64)m>>32);}};
inline void rm(S&s,int t){s.r--;for(int p=0;p<3;p++)s.f[p][t]=s.f[p][s.r];}
void cleanup(S&s){bool ch=true;while(ch){ch=false;for(int t=0;t<s.r;t++)if(!s.f[0][t]||!s.f[1][t]||!s.f[2][t]){rm(s,t);ch=true;t--;}
 for(int i=0;i<s.r&&!ch;i++)for(int j=i+1;j<s.r&&!ch;j++){int e0=s.f[0][i]==s.f[0][j],e1=s.f[1][i]==s.f[1][j],e2=s.f[2][i]==s.f[2][j];int c=e0+e1+e2;
  if(c==3){rm(s,j);rm(s,i);ch=true;}else if(c==2){int p=!e0?0:(!e1?1:2);s.f[p][i]^=s.f[p][j];rm(s,j);ch=true;}}}}
inline bool touches(const S&s,int t){if(!s.f[0][t]||!s.f[1][t]||!s.f[2][t])return true;for(int k=0;k<s.r;k++)if(k!=t){int c=(s.f[0][k]==s.f[0][t])+(s.f[1][k]==s.f[1][t])+(s.f[2][k]==s.f[2][t]);if(c>=2)return true;}return false;}
mutex M; S gbest; atomic<int> gr; string OUT;
void publish(const S&s,int th,u64 st){lock_guard<mutex> l(M);if(s.r>=gbest.r)return;if(!verify(s)){fprintf(stderr,"VERIFY FAILED thread %d\n",th);exit(3);}gbest=s;gr=s.r;
 char nm[300];snprintf(nm,300,"%s/best_n%d_k%d_r%d.txt",OUT.c_str(),N,K,s.r);FILE*f=fopen(nm,"w");fprintf(f,"%d %d %d\n",N,K,s.r);for(int t=0;t<s.r;t++)fprintf(f,"%llu %llu %llu\n",(unsigned long long)s.f[0][t],(unsigned long long)s.f[1][t],(unsigned long long)s.f[2][t]);fclose(f);
 printf("NEW BEST n=%d k=%d rank=%d thread=%d steps=%llu\n",N,K,s.r,th,(unsigned long long)st);fflush(stdout);}
int main(int c,char**v){N=atoi(v[1]);K=atoi(v[2]);NK=N*K;if(NK>64){puts("N*K must be <=64");return 2;}string seed=v[3];int TH=atoi(v[4]);double SEC=atof(v[5]);u64 PL=strtoull(v[6],0,10);int MARGIN=atoi(v[7]);OUT=v[8];int TARGET=c>9?atoi(v[9]):0;
 S s0;s0.r=0;FILE*f=fopen(seed.c_str(),"r");if(!f){puts("no seed");return 2;}int a,r;u32 pl;if(fscanf(f,"%d %u %d",&a,&pl,&r)!=3||a!=N)return 2;vector<array<u64,3>> base(r);for(auto&t:base){if(fscanf(f,"%llu %llu %llu",(unsigned long long*)&t[0],(unsigned long long*)&t[1],(unsigned long long*)&t[2])!=3)return 2;}fclose(f);
 for(int k=0;k<K;k++)for(auto&t:base){s0.f[0][s0.r]=t[0];s0.f[1][s0.r]=t[1]<<(N*k);s0.f[2][s0.r]=t[2]<<(N*k);s0.r++;}
 tensor(s0,TGT);cleanup(s0);if(!verify(s0)){puts("cleanup changed the tensor");return 2;}printf("seed rank %d (= %d x %d) verified\n",s0.r,K,r);fflush(stdout);gbest=s0;gbest.r=s0.r;gr=s0.r;
 auto t0=chrono::steady_clock::now();atomic<bool> stop{false};vector<thread> ths;
 for(int th=0;th<TH;th++)ths.emplace_back([&,th]{Rng R{0x9E3779B97F4A7C15ULL*(u64)(th+1)^(u64)chrono::high_resolution_clock::now().time_since_epoch().count()};if(!R.s)R.s=1;
  S s=s0,snap=s0;int myb=s.r;u64 st=0,last=0;
  while(!stop){st++;if((st&0xFFFFF)==0){if(chrono::duration<double>(chrono::steady_clock::now()-t0).count()>SEC||(TARGET&&gr<=TARGET))stop=true;
    if(gr<myb){lock_guard<mutex> l(M);snap=gbest;myb=gbest.r;s=snap;last=st;}}
   int i=R(s.r),p=R(3);u64 val=s.f[p][i];int j=-1,cnt=0;for(int k=0;k<s.r;k++)if(k!=i&&s.f[p][k]==val){cnt++;if(R(cnt)==0)j=k;}
   if(j>=0){int q=(p+1+R(2))%3,o=3-p-q;s.f[q][i]^=s.f[q][j];s.f[o][j]^=s.f[o][i];
    if(touches(s,i)||touches(s,j)){int b=s.r;cleanup(s);if(s.r<b){if(s.r<myb){myb=s.r;snap=s;last=st;if(s.r<gr)publish(s,th,st);}}}}
   if(st-last>PL){last=st;if(s.r>=myb+MARGIN){s=snap;}else{int a=R(s.r),b=R(s.r);if(a!=b&&s.f[0][a]!=s.f[0][b]&&s.f[1][a]!=s.f[1][b]&&s.f[2][a]!=s.f[2][b]&&s.r+1<MAXR){int P[3]={0,1,2};for(int x=2;x>0;x--){int y=R(x+1);swap(P[x],P[y]);}int A=P[0],B=P[1],C=P[2];
      u64 a1=s.f[A][a],b1=s.f[B][a],c1=s.f[C][a],a2=s.f[A][b],b2=s.f[B][b],c2=s.f[C][b];
      s.f[A][a]=a1;s.f[B][a]=b1^b2;s.f[C][a]=c1; s.f[A][b]=a1;s.f[B][b]=b2;s.f[C][b]=c1^c2; int n=s.r++;s.f[A][n]=a1^a2;s.f[B][n]=b2;s.f[C][n]=c2;cleanup(s);}}}
  }});
 for(auto&t:ths)t.join();double el=chrono::duration<double>(chrono::steady_clock::now()-t0).count();printf("done n=%d k=%d best rank=%d (seed %d) elapsed %.1fs\n",N,K,gbest.r,s0.r,el);if(!verify(gbest)){puts("FINAL VERIFY FAILED");return 3;}puts("final verify ok");}
