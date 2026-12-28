/* Wall-clock animation. Item.res[1] is the onset within a single cue,
   Row.extra is the number of base-character beats in that cue. */
typedef struct {int value,from,to,span; DWORD start;} Fade;
static Fade typeInk[5],cardInk,hintInk,pageInk={255,255,255,0,0};
static int motionOn=1,letterMs=34,layerSerial=1;
static DWORD clockMs(void){
 static LARGE_INTEGER freq; LARGE_INTEGER t;
 if(!freq.QuadPart)QueryPerformanceFrequency(&freq);
 QueryPerformanceCounter(&t);
 return (DWORD)((t.QuadPart/freq.QuadPart)*1000+(t.QuadPart%freq.QuadPart)*1000/freq.QuadPart);
}
static int smooth(int ms,int span){
 if(ms>=span)return 255;
 if(ms<=0)return 0;
 int u=ms*255/span;
 return (u*u*(765-2*u)+32512)/65025;
}
static void setFade(Fade*f,int target){
 *f=(Fade){target,target,target,0,0};
}
static int fadeTo(Fade*f,int target,int length,DWORD now){
 int prev=f->value;
 if(!motionOn){setFade(f,target);return prev!=target;}
 if(f->to!=target){
  f->from=prev;f->to=target;f->start=now;
  f->span=max(1,(abs(target-prev)*length+254)/255);
 }
 if(f->value!=target){
  int a=smooth((int)(now-f->start),f->span);
  f->value=(f->from*(255-a)+target*a+127)/255;
 }
 return prev!=f->value;
}
static int channel(int s){
 if(translation==CHINESE)return s>=3;
 if(s==1)return rubyMode!=2;
 if(s==2)return rubyMode==0;
 return s>=3?translation:1;
}
static void settleInk(void){
 translation=requestedMode;setFade(&pageInk,255);
 for(int i=0;i<5;i++)setFade(&typeInk[i],channel(i)*255);
}
static int animateInk(DWORD now){
 int changed=0;
 /* A standalone page has different line breaks. Fade through a blank
    instant rather than overlapping the two sets of glyphs. */
 if(translation!=requestedMode){
  if(motionOn&&(translation==CHINESE||requestedMode==CHINESE)){
   changed|=fadeTo(&pageInk,0,95,now);
   if(pageInk.value)return changed;
   translation=requestedMode;
   for(int i=0;i<5;i++)setFade(&typeInk[i],channel(i)*255);
  }else translation=requestedMode;
  changed=1;
 }
 changed|=fadeTo(&pageInk,255,145,now);
 for(int i=0;i<5;i++)changed|=fadeTo(&typeInk[i],channel(i)*255,i>=3?195:150,now);
 return changed;
}
typedef struct {DWORD start;int length,age,lastFrame;} Cue;
static Cue cues[24134];
static int currentCue=-1;
enum { SOFT_EDGE=116 };
static int unfinished(int id){
 return id>=0&&id<24134&&cues[id].length!=0;
}
static void endCue(int id){
 if(unfinished(id)){cues[id].length=0;layerSerial++;}
}
static int opacity(int id,const Item*it,int alpha){
 int a=typeInk[it->style].value;
 if(a&&unfinished(id)){
  const Cue*c=&cues[id];
  int dt=c->age-(it->res[1]*(c->length-SOFT_EDGE)+127)/255;
  a=(a*smooth(dt,SOFT_EDGE)+127)/255;
 }
 return ((a*alpha+127)/255*pageInk.value+127)/255;
}
static void advanceCue(int id,int frameNo,DWORD now,int skip){
 if(id<0||id>=24134)return;
 Cue*c=&cues[id];
 if(currentCue!=id&&(!c->lastFrame||frameNo-c->lastFrame>1)){
  if(currentCue>=0&&!rows[currentCue].kind)endCue(currentCue);
  currentCue=id;
  c->start=now;c->age=0;
  int beats=bodyRow(id)->extra;
  c->length=(motionOn&&letterMs&&beats&&!skip)?SOFT_EDGE+min(2200,(beats-1)*letterMs):0;
  layerSerial++;
 }
 c->lastFrame=frameNo;
 if(!c->length)return;
 int age=(int)(now-c->start);
 if(skip||age>=c->length){endCue(id);return;}
 if(age!=c->age){c->age=age;layerSerial++;}
}
