/* Decode the three narrow ID cells at the start of each marked Chinese event.
   Only recognize complete, geometrically valid patterns. The CPU source remains untouched. */
enum { MAX_IDS=40 };
typedef struct {int n,layer,alpha,tc; U16 key[MAX_IDS];} Marks;
typedef struct {IDirect3DBaseTexture9*tex;Marks tags;int serial,width,height,view,paint;} Layer;
static Layer slots[32];static int nextSlot;
static Layer*findLayer(IDirect3DBaseTexture9*t,int create){
 if(!t)return 0;
 for(int i=0;i<32;i++)if(slots[i].tex==t)return &slots[i];
 if(!create)return 0;
 Layer*s=&slots[nextSlot++%32];memset(s,0,sizeof(*s));s->tex=t;return s;
}
static inline int a8(U32 x){return x>>24;}
enum { TC_BIT=0x8000, ID_MASK=0x7fff };
/* 100 = SC, 101 = TC, 111 = compact TC bubbles. */
static int decodeTag(int val,int compact,int tc){
 if(compact){
  int a=val>>10,b=(val>>5)&31,c=val&31;
  if(!tc||a>7||b>9||c>9)return -1;
  val=19667+100*a+10*b+c;
 }else if(tc&&val>=19667&&val<=20466)return -1;
 return val|(tc?TC_BIT:0);
}
static int readTag(const U32*b,int stride,int x,int y,int width,int*color,int*last){
 const U32*p=b+y*stride+x;int v=a8(*p);
 if(!v||v>48||a8(p[-1])<v/2||a8(p[1])<v/2)return -1;
 if(a8(p[-4*stride])||a8(p[45*stride])||a8(p[6*stride])>49)return -1;
 if(a8(p[47*stride])<v/2||a8(p[47*stride])>48||a8(p[40*stride])<v/2||a8(p[40*stride])>48)return -1;
 if(a8(p[-stride])<v/2||a8(p[stride])<v/2||a8(p[47*stride+1])<v/2||a8(p[47*stride-1])<v/2)return -1;
 if(a8(p[3*stride])>v/2||a8(p[44*stride])>v/2||a8(p[51*stride])>v/2)return -1;
 int val=0,tc=0,compact=0;*color=(*p)&0xffffff;
 for(int k=0;k<3;k++){
  const U32*q=p+(k==0?0:k==1?7:15);
  int a=a8(*q);if(a==0){if(k!=0&&a8(p[40*stride])&&a8(p[-stride+1])&&v>=2)return -2;return -1;}
  if(a>48||a8(q[47*stride])<a/2||a8(q[47*stride])>48||a8(q[-4*stride])||a8(q[45*stride]))return -1;
  int flag=a8(q[40*stride]);
  if(flag>49||a8(q[3*stride])>a/2)return -1;
  if(k==1)compact=flag*2>=a;
  if(k==2)tc=flag*2>=a;
  int digit=0;
  for(int i=1;i<6;i++){
   int dy=(27*i+2)/4;int z=a8(q[stride*dy]);
   if(z>49||a8(q[stride*dy-1])>49||a8(q[stride*dy+1])>49)return -1;
   if(z*2>=a)digit|=1<<(i-1);
   if(a>6 && (a8(q[stride*dy-1])*2>=a)!=(z*2>=a))return -1;
  }
  val=val*32+digit;*last=a;
 }
 return decodeTag(val,compact,tc);
}
static Marks scanTags(const U32*buf,int stride,int width,int height){
 Marks m={.alpha=255};
 int foundPart=0;
 for(int y=4;y<height-51;y++){
  const U32*p=buf+y*stride;
  for(int x=2;x<width-17;x+=2){
   if(!p[x]||a8(p[x])>48||a8(p[x])<2||!p[x+1])continue;
   int c=0,last=0,id=readTag(buf,stride,x,y,width,&c,&last);
   if(id==-2){foundPart++;continue;}
   if(id<0)continue;
   int tc=!!(id&TC_BIT);id&=ID_MASK;
   if(id>=24134||!rows[id].count)continue;
   if(m.n&&m.tc!=tc)continue;
   m.tc=tc;
   if(height==405&&(id<19667||id>20466))continue;
   if(!m.n)m.layer=!c?EDGE:((c&255)>219||(c>>8&255)>219||(c>>16)>219)?FILL:FULL;
   if(!m.n || m.key[m.n-1]!=id){
    m.key[m.n++]=id;
    m.alpha=height==405?min(255,85+last*9):m.layer?255:min(255,100+last*5);
   }
   if(m.n==MAX_IDS)return m;
   x+=17;
  }
 }
 /* Earlier lines are already dimmed on the CPU sheet. The most recent
    old line is faded later by the game, at draw time. Preserve both paths.
    Measure opaque ink, not the intentionally faint ID cells. */
 if(m.n>0&&m.layer!=FULL&&height!=405){
  int peak=0;
  for(int y=0;y<height&&peak<254;y++){
   const U32*p=buf+y*stride;
   for(int x=0;x<width;x++)peak=max(peak,a8(p[x]));
  }
  m.alpha=peak>=254?255:peak;
 }
 if(!m.n&&foundPart)m.n=-1;
 return m;
}
