/* A word points to a particular Japanese/Chinese clause. Keep its ink clear
   and place the card as close as possible. Previous clauses can be covered. */
static void cursorXY(int id,int*cx,int*cy);
static int cardOwner=-1;
enum { MAX_LINES=40, MAX_TRIAL=2*MAX_LINES+12 };
typedef struct {int l,t,r,b;} InkRect;
typedef struct {InkRect line[MAX_LINES];int n,band,rule,ceiling;} TextArea;

static int hitBand(const Row*r,const Hit*h){
 int nearest=0,dist=100000;
 for(U32 i=r->first;i<r->first+r->count;i++){
  const Item*it=items+i;if(it->style)continue;
  const Glyph*g=glyphs+it->gid;
  int delta=abs(2*it->y+g->h-h->b-h->y)+
   2*max(0,max(h->x-it->x-g->w,it->x-h->r));
  if(delta<dist){nearest=it->res[0];dist=delta;}
 }
 return nearest;
}
static void protectWord(TextArea*a){
 memset(a,0,sizeof(*a));
 const Row*r=rows+cardOwner;
 a->band=hitBand(r,card);
 a->rule=card->b+1;
 a->ceiling=card->y;
 int upper=min(24121,cardOwner+MAX_IDS+1);
 for(int id=max(0,cardOwner-MAX_IDS);id<upper;id++){
  const Row*q=rows+id;
  if(q->page!=r->page||!q->count||q->kind)continue;
  for(U32 i=q->first;i<q->first+q->count;i++){
   const Item*v=items+i;
   if(v->res[0]!=a->band||!visible(v))continue;
   const Glyph*g=glyphs+v->gid;
   int wobble=(v->effect&2)?3:0;
   int x=v->x,y=v->y-wobble,x1=x+g->w,y1=v->y+g->h+wobble;
   if(x1>card->x&&x<card->r){
    if(v->style==0&&v->y<card->b&&v->y+g->h>card->y)a->rule=max(a->rule,y1+1);
    if(v->style<3&&y1>=card->y-13&&y<card->b)a->ceiling=min(a->ceiling,y);
   }
   int j=a->n-1;
   for(;j>=0;j--)if(max(y,a->line[j].t)+1<min(y1,a->line[j].b))break;
   if(j<0){
    if(a->n<MAX_LINES){a->line[a->n++]=(InkRect){x,y,x1,y1};continue;}
    j=0;
   }
   InkRect*z=a->line+j;z->l=min(z->l,x);z->t=min(z->t,y);
   z->r=max(z->r,x1);z->b=max(z->b,y1);
  }
 }
 /* Include two transparent pixels below the hairline. */
 a->line[a->n<MAX_LINES?a->n++:MAX_LINES-1]=(InkRect){card->x,a->ceiling,card->r,a->rule+4};
}
static int intersects(const InkRect*b,int x,int y,int w,int h,int padding){
 return x<b->r+padding&&x+w>b->l-padding&&y<b->b+padding&&y+h>b->t-padding;
}
static void addTrial(int*pool,int*n,int v,int base,int limit){
 v=max(base,min(limit,v));
 for(int j=0;j<*n;j++)if(pool[j]==v)return;
 if(*n<MAX_TRIAL)pool[(*n)++]=v;
}
static int placeCard(const TextArea*a,int active,int w,int h,int*x,int*y){
 int best=0x7fffffff,center=(card->x+card->r)/2;
 int left=8,right=1519-w,top=6,bottom=922-h;
 int xs[MAX_TRIAL],ys[MAX_TRIAL],nx=0,ny=0,cx,cy;
 cursorXY(active,&cx,&cy);cx=min(cx,1472);
 InkRect cursor={cx-3,cy-24,cx+64,cy+24};
 /* Give taller panels an outward bias when both sides of the word
    are free. The hovered word stays over the panel with a small inset.
    Keep the original compact placement when the extra row is absent. */
 int anchor=center-w/2;
 if(h>=200){
  int room=max(0,(w-(card->r-card->x))/2-40);
  int shift=min(214,room)*min(188,abs(center-752))/188;
  anchor+=center<752?-shift:shift;
 }
 anchor=max(left,min(right,anchor));
 addTrial(xs,&nx,anchor,left,right);
 addTrial(xs,&nx,center-w/2,left,right);
 addTrial(ys,&ny,a->rule+12,top,bottom);
 addTrial(ys,&ny,a->ceiling-9-h,top,bottom);
 addTrial(ys,&ny,(a->ceiling+a->rule-h)/2,top,bottom);
 for(int k=0;k<a->n;k++){
  InkRect r=a->line[k];
  addTrial(xs,&nx,r.r+9,left,right);addTrial(xs,&nx,r.l-9-w,left,right);
  addTrial(ys,&ny,r.b+9,top,bottom);addTrial(ys,&ny,r.t-9-h,top,bottom);
 }
 addTrial(xs,&nx,cursor.r+6,left,right);addTrial(xs,&nx,cursor.l-6-w,left,right);
 addTrial(ys,&ny,cursor.b+6,top,bottom);addTrial(ys,&ny,cursor.t-6-h,top,bottom);
 addTrial(ys,&ny,top,top,bottom);addTrial(ys,&ny,bottom,top,bottom);
 for(int j=0;j<ny;j++)for(int i=0;i<nx;i++){
  int lx=xs[i],ty=ys[j];
  if(intersects(a->line+a->n-1,lx,ty,w,h,7))continue;
  int dx=max(0,max(lx-center,center-lx-w)),dy=max(0,max(ty-a->rule,a->ceiling-ty-h));
  int score=dx*5+dy*4+abs(lx-anchor)+abs(2*ty+h-card->y-card->b)/6;
  if(ty<card->y)score+=15;
  if(intersects(&cursor,lx,ty,w,h,3))score+=8500;
  if(score>=best)continue;
  for(int k=0;k<a->n-1&&score<best;k++)if(intersects(a->line+k,lx,ty,w,h,7)){
   if(intersects(a->line+k,lx,ty,w,h,1))score+=100000;
   else score+=1800;
  }
  if(score<best){best=score;*x=lx;*y=ty;}
 }
 return best;
}


/* If the ordinary padding would force the definition past the next line,
   use a tighter frame. Keep every glyph and its advance at full size. */
enum { PAD_CUT_X=24,PAD_CUT_Y=16 };
static int wordGap(int x,int y,int w,int h){
 return max(0,max(x-card->r,card->x-x-w))+max(0,max(y-card->b,card->y-y-h));
}
static int fitCard(const TextArea*a,int active,int*w,int*h,int*x,int*y,int*px,int*py){
 *px=0;*py=0;
 int score=placeCard(a,active,*w,*h,x,y);
 int dist=wordGap(*x,*y,*w,*h);
 if(score<8500&&dist<=120)return score;
 for(int t=1;t<4;t++){
  int cx=(t&2)?PAD_CUT_X:0,cy=(t&1)?PAD_CUT_Y:0;
  int ww=*w-2*cx,hh=*h-2*cy,xx=0,yy=0;
  if(ww<260||hh<73)continue;
  int b=placeCard(a,active,ww,hh,&xx,&yy);
  int d=wordGap(xx,yy,ww,hh);
  if(b<score&&(d+26<dist||score>=8500)){
   *px=cx;*py=cy;*x=xx;*y=yy;score=b;dist=d;
   if(d<=90)break;
  }
 }
 *w-=2*(*px);*h-=2*(*py);
 return score;
}
