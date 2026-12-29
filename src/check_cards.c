/* Standalone QA for every lookup area, using the exact shipped placement code. */
#include <windows.h>
#include <stdio.h>
#include "book.h"
enum {MAX_IDS=40};
#include "panelpos.h"
static void cursorXY(int id,int*cx,int*cy){
 const Row*r=&rows[id];*cx=r->cx;*cy=r->cy;
 if(!translation)for(U32 i=r->count;i>0;i--){
  const Item*it=&items[r->first+i-1];if(it->style)continue;
  const Glyph*g=&glyphs[it->gid];*cx=it->x+g->w+16;*cy=it->y+g->h/2;break;
 }
}
int main(){
 if(!openBook())return 11;
 FILE*f=fopen("audit\\bounds.csv","w");
 fprintf(f,"record,mode,hit,panel,band,x,y,w,h,posX,posY,panelWidth,panelHeight,dx,dy,coverage,clearance,score\n");
 int errors=0;
 for(int m=0;m<12;m++){
  selectBook(m>=6);
  translation=(m%6)<3;rubyMode=m%3;
  int total=0,touch=0,nospace=0,below=0,minroom=1000,farCount=0,worst=0,occluded=0,worstk=0,near60=0,noBand=0,arrow=0;
  long long all=0;
  for(int k=0;k<24015;k++){
   const Row*r=rows+k;if(!r->hcount||r->kind)continue;
   cardOwner=k;
   for(U32 j=r->hfirst;j<r->hfirst+r->hcount;j++){
    card=hits+j;total++;
    const Panel*p=panels+card->off;
    TextArea a;protectWord(&a);
    if(!a.band)noBand++;
    int x=0,y=0,w=p->w,h=p->h,px,py,score=fitCard(&a,k,&w,&h,&x,&y,&px,&py);
    if(score==0x7fffffff||x<8||x+w>1519||y<6||y+h>922)nospace++;
    if(y>card->b)below++;
    int dx=max(0,max(x-card->r,card->x-x-w)),dy=max(0,max(y-card->b,card->y-y-h));
    int d=dx+dy;all+=d;
    if(d>=230)farCount++;
    if(d<=70)near60++;
    if(d>worst){worst=d;worstk=k;}
    int overlap=0,room=1000,cx,cy;
    cursorXY(k,&cx,&cy);cx=min(cx,1472);
    if(intersects(&(InkRect){cx,cy-23,cx+60,cy+23},x,y,w,h,0)){arrow++;printf("    cursor hit mode=%d k=%d j=%d x/y=%d/%d w/h=%d/%d mark=%d/%d\n",m,k,j,x,y,w,h,cx,cy);}
    for(int t=max(k-MAX_IDS,0);t<min(k+MAX_IDS+1,24121);t++){
     const Row*q=rows+t;if(q->page!=r->page||q->kind)continue;
     for(U32 z=q->first;z<q->first+q->count;z++){
      const Item*it=items+z;if(!visible(it))continue;
      const Glyph*g=glyphs+it->gid;int wobble=(it->effect&2)?3:0;
      InkRect area={it->x,it->y-wobble,it->x+g->w,it->y+g->h+wobble};
      if(it->res[0]==a.band&&intersects(&area,x,y,w,h,0))overlap++;
      if(area.l<card->r-2&&area.r>card->x+2&&area.b>=card->b-1){
       if(area.t>=card->b||it->style==3||it->style==4){
        if(area.b>a.rule)room=min(room,area.t-a.rule-3);
       }else if(area.b>a.rule)room=min(room,a.rule-area.b);
      }
     }
    }
    if(overlap)occluded++;
    if(room<=0)touch++;
    minroom=min(minroom,room);
    if(m%6==0||overlap||room<=0||score>=100000)fprintf(f,"%d,%d,%d,%u,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n",k,m,j,card->off,a.band,card->x,card->y,card->r-card->x,card->b-card->y,x,y,w,h,dx,dy,overlap,room,score);
   }
  }
  printf("mode %d total %d max %d(k%d) avg %.2f near70 %d farCount230 %d below %d overlap %d illegal %d ruleTouch %d minClearance %d arrow %d noband %d\n",m,total,worst,worstk,(double)all/total,near60,farCount,below,occluded,nospace,touch,minroom,arrow,noBand);
  errors+=occluded+nospace+touch+noBand+arrow;fflush(stdout);
 }
 fclose(f);
 return errors?1:0;
}
