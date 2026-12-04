// Copyright 2026 prvsiyan (Kaggle). Licensed under the Apache License, Version 2.0.
// Minimal KMB v2 reader. Layout read from kirilltym's rewrite() cell and confirmed against verifier receipts.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64;
enum { POP=0x01, TAG=0x06, Z=0x10, X=0x11, R=0x12, CZ=0x20, CX=0x21, SWAP=0x22, CCZ=0x30, CCX=0x31, CSWAP=0x32,
       ST0=0x40, ST1=0x41, INV=0x42, HMR=0x50, NEGIF=0x80, PUSH=0x81, ZIF=0x90, XIF=0x91, RIF=0x92, CZIF=0xa0, CXIF=0xa1, SWAPIF=0xa2,
       ST0IF=0xc0, ST1IF=0xc1, INVIF=0xc2, HMRIF=0xd0 };
typedef struct { u8 op; u8 depth; u16 q[3]; u32 bit; u32 cond; } Op;   // q order: triple (a,b,t), pair (c,t), single (q)
typedef struct { u64 n; u32 nq, nbits; Op *ops; u8 *base; size_t size; u64 counts[9]; size_t reg_end; } Circ;
static const char *opname(int o){ switch(o){case POP:return "POP";case TAG:return "TAG";case Z:return "Z";case X:return "X";case R:return "R";case CZ:return "CZ";case CX:return "CX";case SWAP:return "SWAP";case CCZ:return "CCZ";case CCX:return "CCX";case CSWAP:return "CSWAP";case ST0:return "ST0";case ST1:return "ST1";case INV:return "INV";case HMR:return "HMR";case NEGIF:return "NEGif";case PUSH:return "PUSH";case ZIF:return "Zif";case XIF:return "Xif";case RIF:return "Rif";case CZIF:return "CZif";case CXIF:return "CXif";case SWAPIF:return "SWAPif";case ST0IF:return "ST0if";case ST1IF:return "ST1if";case INVIF:return "INVif";case HMRIF:return "HMRif";default:return "?";}}
static Circ load(const char *path){
  Circ c; memset(&c,0,sizeof c);
  int fd=open(path,O_RDONLY); struct stat st; fstat(fd,&st); c.size=st.st_size;
  u8 *d=mmap(0,c.size,PROT_READ,MAP_SHARED,fd,0); c.base=d;
  u32 h[4]; memcpy(h,d+16,16); c.nq=h[1]; c.nbits=h[2]; u32 regs=h[3];
  memcpy(c.counts,d+32,72);
  size_t off=104; for(u32 i=0;i<regs;i++){ u64 kv[2]; memcpy(kv,d+off,16); off+=16+kv[1]; }
  c.reg_end=off;
  u8 *pk[12]; u64 sz[12];
  for(int k=1;k<=11;k++){ u64 kv[2]; memcpy(kv,d+off,16); off+=16; pk[k]=d+off; sz[k]=kv[1]; off+=kv[1]; }
  c.n=c.counts[0]; c.ops=malloc(sizeof(Op)*c.n);
  u32 *t0=(u32*)pk[2],*t1=(u32*)pk[3],*t2=(u32*)pk[4],*p0=(u32*)pk[5],*p1=(u32*)pk[6],*s0=(u32*)pk[7],*bt=(u32*)pk[8],*cd=(u32*)pk[9];
  int depth=0;
  for(u64 i=0;i<c.n;i++){ u8 o=pk[1][i]; Op *p=&c.ops[i]; memset(p,0,sizeof *p); p->op=o; int ar=o&48;
    if(ar==48){p->q[0]=*t0++;p->q[1]=*t1++;p->q[2]=*t2++;} else if(ar==32){p->q[0]=*p0++;p->q[1]=*p1++;} else if(ar==16){p->q[0]=*s0++;}
    if(o&64)p->bit=*bt++; if(o&128)p->cond=*cd++;
    if(o==POP)depth--;
    p->depth=depth;
    if(o==PUSH)depth++;
  }
  return c;
}
