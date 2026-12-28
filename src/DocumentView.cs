using System;
using System.Drawing;
using System.Windows.Forms;
using System.Collections.Generic;

internal sealed partial class Setup {
 // A fixed number of complete lines keeps the final row visible at every DPI.
 // Use the same two font atlases as the labels. Only the document in memory is
 // selectable. No file, browser or external viewer is opened.
 sealed class DocumentView:Control {
  struct Row {
   internal int Start,End;
   internal Row(int a,int b){Start=a;End=b;}
  }
  readonly Setup owner;
  readonly List<Row> rows=new List<Row>();
  readonly Dictionary<char,float> widths=new Dictionary<char,float>();
  const int Count=8;
  const float PointSize=16;
  int top,anchor,tail,remainder,grab=-1;
  bool selecting;
  int Limit {get{return Math.Max(0,rows.Count-Count);}}
  int Usable {get{return Width-owner.D(29);}}
  int Track {get{return Height-owner.D(12);}}
  int Thumb {get{return Math.Min(Track,Math.Max(owner.D(20),Track*Count/Math.Max(Count,rows.Count)));}}
  int ThumbY {get{return owner.D(6)+(Track-Thumb)*top/Math.Max(1,Limit);}}
  int Y(int row){return Height*row/Count;}
  int FindLine(int y){return Math.Max(0,Math.Min(rows.Count-1,top+Math.Min(Count-1,Math.Max(0,y*Count/Height))));}
  internal DocumentView(Setup form) {
   owner=form;
   SetStyle(ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.Selectable|
            ControlStyles.AllPaintingInWmPaint|ControlStyles.Opaque,true);
   TabStop=true;Cursor=Cursors.IBeam;
   AccessibleRole=AccessibleRole.Text;BackColor=Color.FromArgb(6,37,51);
  }
  float Length(char ch){
   float amount;
   if(!widths.TryGetValue(ch,out amount)){
    amount=owner.Measure(ch.ToString(),PointSize*owner.scale);
    widths[ch]=amount;
   }
   return amount;
  }
  static bool Western(char c){return c>32&&c<127;}
  protected override void OnTextChanged(EventArgs e){
   base.OnTextChanged(e);
   rows.Clear();top=anchor=tail=remainder=0;selecting=false;grab=-1;
   string text=Text;
   for(int pos=0;pos<text.Length;){
    int start=pos,word=-1;
    float w=0;
    while(pos<text.Length&&text[pos]!='\n'){
     char ch=text[pos];w+=Length(ch);
     if(pos>start&&w>Usable-owner.D(4)){
      if(Western(ch)&&word>start+(pos-start)/3)pos=word;
      else if(pos>start+1&&"。，：；？、！）」』】".IndexOf(ch)>=0)pos--;
      break;
     }
     if(Char.IsWhiteSpace(ch)||"/-".IndexOf(ch)>=0||ch>127)word=pos+1;
     pos++;
    }
    rows.Add(new Row(start,pos));
    if(pos<text.Length&&text[pos]=='\n')pos++;
   }
   Invalidate();
  }
  internal void ScrollTo(int first){top=Math.Max(0,Math.Min(first,Limit));Invalidate();}
  int At(Point pt){
   if(rows.Count==0)return 0;
   Row line=rows[FindLine(pt.Y)];
   float x=owner.D(3);
   string text=Text;
   for(int i=line.Start;i<line.End;i++){
    float a=Length(text[i]);if(pt.X<x+a*.5f)return i;x+=a;
   }
   return line.End;
  }
  protected override void OnMouseWheel(MouseEventArgs e){
   remainder+=e.Delta;int ticks=remainder/120;remainder-=120*ticks;
   if(ticks!=0)ScrollTo(top-3*ticks);
  }
  protected override void OnMouseDown(MouseEventArgs e){
   base.OnMouseDown(e);if(e.Button!=MouseButtons.Left)return;
   Focus();
   if(e.X>Usable){
    if(e.Y>=ThumbY&&e.Y<ThumbY+Thumb){grab=e.Y-ThumbY;Capture=true;}
    else ScrollTo(top+(e.Y<ThumbY?1-Count:Count-1));
   }else{
    selecting=true;Capture=true;anchor=tail=At(e.Location);Invalidate();
   }
  }
  protected override void OnMouseMove(MouseEventArgs e){
   base.OnMouseMove(e);
   Cursor=e.X>Usable||grab>=0?Cursors.Hand:Cursors.IBeam;
   if(grab>=0)ScrollTo((e.Y-grab-owner.D(6))*Limit/Math.Max(1,Track-Thumb));
   if(selecting){
    if(e.Y<0)ScrollTo(top-1);if(e.Y>Height)ScrollTo(top+1);
    tail=At(e.Location);Invalidate();
   }
  }
  protected override void OnMouseUp(MouseEventArgs e){
   selecting=false;grab=-1;Capture=false;base.OnMouseUp(e);
  }
  protected override void OnMouseCaptureChanged(EventArgs e){
   base.OnMouseCaptureChanged(e);
   if(!Capture){selecting=false;grab=-1;}
  }
  protected override bool ProcessCmdKey(ref Message m,Keys key){
   switch(key){
    case Keys.Up:ScrollTo(top-1);break;
    case Keys.Down:ScrollTo(top+1);break;
    case Keys.PageUp:ScrollTo(top-Count+1);break;
    case Keys.PageDown:ScrollTo(top+Count-1);break;
    case Keys.Home:ScrollTo(0);break;
    case Keys.End:ScrollTo(Limit);break;
    case Keys.Control|Keys.A:anchor=0;tail=Text.Length;Invalidate();break;
    case Keys.Control|Keys.C:
     if(anchor!=tail){
      string s=Text.Substring(Math.Min(anchor,tail),Math.Abs(anchor-tail)).Replace("\n","\r\n");
      try{Clipboard.SetText(s);}catch(System.Runtime.InteropServices.ExternalException){System.Media.SystemSounds.Beep.Play();}
     }
     break;
    default:return base.ProcessCmdKey(ref m,key);
   }
   return true;
  }
  protected override void OnPaint(PaintEventArgs e){
   Graphics g=e.Graphics;g.Clear(BackColor);Quality(g);
   string text=Text;
   int a=Math.Min(anchor,tail),b=Math.Max(anchor,tail);
   for(int i=0;i<Count&&top+i<rows.Count;i++){
    Row line=rows[top+i];
    if(line.Start==line.End)continue;
    int x=owner.D(3),y=Y(i),h=Y(i+1)-y;
    if(a<b&&line.Start<b&&line.End>a){
     float left=x,right=x;
     for(int k=line.Start;k<line.End&&k<b;k++){
      float w=Length(text[k]);right+=w;if(k<a)left+=w;
     }
     using(var br=new SolidBrush(Color.FromArgb(28,100,114)))g.FillRectangle(br,left,y,right-left,h);
    }
    owner.Line(g,text.Substring(line.Start,line.End-line.Start),new Rectangle(x,y,Usable,h),PointSize,false);
   }
   if(Limit>0){
    float cx=Width-owner.D(8);
    using(var pen=new Pen(Color.FromArgb(59,114,129),Math.Max(1,owner.scale)))
     g.DrawLine(pen,cx,owner.D(6),cx,owner.D(6)+Track);
    using(var pen=new Pen(Color.FromArgb(134,220,218),Math.Max(2,3*owner.scale))){
     pen.StartCap=pen.EndCap=System.Drawing.Drawing2D.LineCap.Round;
     g.DrawLine(pen,cx,ThumbY,cx,ThumbY+Thumb);
    }
   }
  }
 }
}