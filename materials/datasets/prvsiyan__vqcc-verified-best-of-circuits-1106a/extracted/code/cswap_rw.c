// Copyright 2026 prvsiyan (Kaggle). Licensed under the Apache License, Version 2.0.
#include "kmb.h"
// Rewrite CSWAP(s,x,y) whose outputs x,y are both unread until their unconditional HMRs at depth 0:
//   CSWAP(s,x,y) ... HMR(x->bx) ... HMR(y->by)   ==   CX(y->x); HMR(y->by); CZ(s,x) if by; HMR(x->bx); INV(by) if bx
// Per outcome: (bx,by) = (a, a^b) where a,b are the new outcomes; the phases agree on every basis state.
static void wr(FILE*f,const void*p,size_t n){ if(fwrite(p,1,n,f)!=n){perror("write");exit(1);} }
int main(int ac,char**av){ Circ c=load(av[1]); const char*out=av[2]; int maxsites=ac>3?atoi(av[3]):1000000;
  u8 *live=malloc(c.nq); memset(live,1,c.nq); u64 *die=calloc(c.nq,8); u8 *dk=calloc(c.nq,1);
  int ns=0; static u64 site[100000],hx[100000],hy[100000];
  for(u64 i=c.n;i-->0;){ Op*p=&c.ops[i]; int o=p->op; u16 *q=p->q;
    switch(o){
      case HMR: if(!p->depth){live[q[0]]=0;die[q[0]]=i;dk[q[0]]=1;} else live[q[0]]=1; break;
      case R: if(!p->depth){live[q[0]]=0;die[q[0]]=i;dk[q[0]]=2;} else live[q[0]]=1; break;
      case CX: case CXIF: if(live[q[1]]) live[q[0]]=1; break;
      case CZ: case CZIF: live[q[0]]=live[q[1]]=1; break;
      case SWAP: { u8 t=live[q[0]];live[q[0]]=live[q[1]];live[q[1]]=t; u64 d=die[q[0]];die[q[0]]=die[q[1]];die[q[1]]=d; t=dk[q[0]];dk[q[0]]=dk[q[1]];dk[q[1]]=t; } break;
      case CCX: live[q[0]]=live[q[1]]=1; break;
      case CCZ: live[q[0]]=live[q[1]]=live[q[2]]=1; break;
      case CSWAP: { int a=live[q[1]],b=live[q[2]]; if(!a&&!b&&!p->depth&&dk[q[1]]==1&&dk[q[2]]==1){ site[ns]=i; hx[ns]=die[q[1]]; hy[ns]=die[q[2]]; ns++; } live[q[0]]=live[q[1]]=live[q[2]]=1; } break;
      default: { int ar=o&48; if(ar==48){live[q[0]]=live[q[1]]=live[q[2]]=1;} else if(ar==32){live[q[0]]=live[q[1]]=1;} else if(ar==16){live[q[0]]=1;} }
    }
  }
  if(ns>maxsites) ns=maxsites;   // sites are listed from the end; keep the last `maxsites`
  // Safety checks: between the CSWAP and both deaths nothing else touches x or y, and the two result bits are neither read nor written.
  u8 *skip=calloc(c.n,1); int *at=malloc(sizeof(int)*c.n); memset(at,-1,sizeof(int)*c.n);
  for(int s=0;s<ns;s++){ Op*p=&c.ops[site[s]]; u16 x=p->q[1],y=p->q[2]; u32 bx=c.ops[hx[s]].bit, by=c.ops[hy[s]].bit;
    if(c.ops[hx[s]].op!=HMR||c.ops[hy[s]].op!=HMR||c.ops[hx[s]].q[0]!=x||c.ops[hy[s]].q[0]!=y||p->q[0]==x||p->q[0]==y||bx==by){printf("bad site %d\n",s);return 1;}
    u64 end=hx[s]>hy[s]?hx[s]:hy[s];
    for(u64 j=site[s]+1;j<=end;j++){ if(j==hx[s]||j==hy[s]) continue; Op*q=&c.ops[j]; int ar=q->op&48;
      int t= ar==48?(q->q[0]==x||q->q[1]==x||q->q[2]==x||q->q[0]==y||q->q[1]==y||q->q[2]==y): ar==32?(q->q[0]==x||q->q[1]==x||q->q[0]==y||q->q[1]==y): ar==16?(q->q[0]==x||q->q[0]==y):0;
      int b=((q->op&64)&&(q->bit==bx||q->bit==by))||((q->op&128)&&(q->cond==bx||q->cond==by));
      if(t||b){printf("conflict site %d at %llu op %s\n",s,j,opname(q->op));return 1;} }
    if(skip[hx[s]]||skip[hy[s]]||at[site[s]]>=0){printf("overlap %d\n",s);return 1;}
    skip[hx[s]]=skip[hy[s]]=1; at[site[s]]=s; }
  // Count the new stream.
  u64 n2=0,t2=0,p2=0,s2=0,b2=0,c2=0;
  #define CNT(o) do{ int _o=(o); n2++; int _a=_o&48; if(_a==48)t2++; else if(_a==32)p2++; else if(_a==16)s2++; if(_o&64)b2++; if(_o&128)c2++; }while(0)
  for(u64 i=0;i<c.n;i++){ if(skip[i]) continue; if(at[i]>=0){ CNT(CX); CNT(HMR); CNT(CZIF); CNT(HMR); CNT(INVIF); } else CNT(c.ops[i].op); }
  u64 cnt[9]; memcpy(cnt,c.counts,72);
  printf("sites %d  ops %llu->%llu triples %llu->%llu pairs %llu->%llu singles %llu->%llu bits %llu->%llu conds %llu->%llu\n",ns,cnt[0],n2,cnt[1],t2,cnt[2],p2,cnt[3],s2,cnt[4],b2,cnt[5],c2);
  u8 *P1=malloc(n2); u32 *T0=malloc(4*t2),*T1=malloc(4*t2),*T2=malloc(4*t2),*Q0=malloc(4*p2),*Q1=malloc(4*p2),*S0=malloc(4*s2+4),*BT=malloc(4*b2+4),*CD=malloc(4*c2+4);
  u64 a=0,ti=0,pi=0,si=0,bi=0,ci=0;
  #define EMIT(o,q0,q1,q2,bit,cond) do{ int _o=(o); P1[a++]=_o; int _a=_o&48; if(_a==48){T0[ti]=q0;T1[ti]=q1;T2[ti]=q2;ti++;} else if(_a==32){Q0[pi]=q0;Q1[pi]=q1;pi++;} else if(_a==16){S0[si++]=q0;} if(_o&64)BT[bi++]=bit; if(_o&128)CD[ci++]=cond; }while(0)
  for(u64 i=0;i<c.n;i++){ if(skip[i]) continue; Op*p=&c.ops[i];
    if(at[i]>=0){ int s=at[i]; u16 sc=p->q[0],x=p->q[1],y=p->q[2]; u32 bx=c.ops[hx[s]].bit, by=c.ops[hy[s]].bit;
      EMIT(CX,y,x,0,0,0); EMIT(HMR,y,0,0,by,0); EMIT(CZIF,sc,x,0,0,by); EMIT(HMR,x,0,0,bx,0); EMIT(INVIF,0,0,0,by,bx); }
    else EMIT(p->op,p->q[0],p->q[1],p->q[2],p->bit,p->cond); }
  if(a!=n2||ti!=t2||pi!=p2||si!=s2||bi!=b2||ci!=c2){puts("count mismatch");return 1;}
  FILE*f=fopen(out,"wb"); u8 *d=c.base;
  wr(f,d,32); cnt[0]=n2;cnt[1]=t2;cnt[2]=p2;cnt[3]=s2;cnt[4]=b2;cnt[5]=c2; wr(f,cnt,72);
  wr(f,d+104,c.reg_end-104);
  size_t off=c.reg_end; u64 kv[2];
  void *bufs[12]={0,P1,T0,T1,T2,Q0,Q1,S0,BT,CD,0,0}; u64 sizes[12]={0,n2,4*t2,4*t2,4*t2,4*p2,4*p2,4*s2,4*b2,4*c2,0,0};
  for(int k=1;k<=11;k++){ memcpy(kv,d+off,16); off+=16; if(k<=9){ u64 h[2]={kv[0],sizes[k]}; wr(f,h,16); wr(f,bufs[k],sizes[k]); } else { wr(f,kv,16); wr(f,d+off,kv[1]); } off+=kv[1]; }
  if(off!=c.size){printf("trailing %zu\n",c.size-off);}
  fclose(f); printf("wrote %s\n",out); return 0; }
