using System;
using System.IO;
using System.Text;
using System.Drawing;
using System.Drawing.Imaging;
using System.Drawing.Drawing2D;
using System.Windows.Forms;
using System.Threading;
using System.Reflection;
using System.Runtime.InteropServices;
using Microsoft.Win32;
using System.Collections.Generic;
using System.Text.RegularExpressions;
[assembly: AssemblyTitle("魔法使之夜 日中双语补丁")]
[assembly: AssemblyDescription("Yozora / Steam ver 1.2 / Build 27223256")]
[assembly: AssemblyProduct("Yozora")]
[assembly: AssemblyCompany("林雕")]
[assembly: AssemblyCopyright("双语版制作　林雕　|　简中翻译　澄空汉化组　|　繁中译文　Steam 官方　|　注音与词典参考　《魔夜读本》")]
[assembly: AssemblyVersion("1.1.0.0")]
[assembly: AssemblyFileVersion("1.1.0.0")]
internal sealed partial class Setup:Form {
 const string Game="WITCH ON THE HOLY NIGHT";
 static Image LoadSkin(string name) {
  using(Stream s=Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
  using(var a=new Bitmap(s))return new Bitmap(a);
 }
 static readonly Bitmap frame=(Bitmap)LoadSkin("Yozora.frame"), words=(Bitmap)LoadSkin("Yozora.words");
 string folder="",message="";
 readonly ChapterBox check;
 readonly HintButton browse,install,restore,verify,close,mini;
 readonly ToolTip tips=new ToolTip();
 bool hasRecord;
 bool busy;
 bool freshChapterChoice=true;
 readonly float scale;
 // Every child paints its entire surface, including the area outside the
 // artwork. WinForms can reuse a double buffer from a different control.
 readonly Bitmap backdrop;
 void PaintBase(Graphics g,int x,int y){
  g.DrawImageUnscaled(backdrop,-x,-y);
 }
 int progress;
 static readonly Color ice=Color.FromArgb(171,233,236),mint=Color.FromArgb(159,240,224);
 static string Find(){
  var roots=new List<string>();
  roots.Add(AppDomain.CurrentDomain.BaseDirectory);
  var paths=new List<string>();
  paths.Add(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),"Steam"));
  try{
   string p=Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam","SteamPath","") as string;
   if(!String.IsNullOrWhiteSpace(p))paths.Add(p.Replace('/','\\'));
  }catch{}
  foreach(var p in paths){
   roots.Add(Path.Combine(p,"steamapps","common",Game));
   try {
    string f=Path.Combine(p,"steamapps","libraryfolders.vdf");
    if(File.Exists(f))foreach(string ln in File.ReadLines(f)){
     var m=Regex.Match(ln,"^\\s*\"path\"\\s+\"([^\"]+)\"");
     if(m.Success)roots.Add(Path.Combine(m.Groups[1].Value.Replace(@"\\",@"\"),"steamapps","common",Game));
    }
   }catch{}
  }
  foreach(var path in roots)if(File.Exists(Path.Combine(path,"WoH.exe")))return Path.GetFullPath(path).TrimEnd('\\');
  return "";
 }
 int D(int n){return (int)Math.Round(n*scale);}
 Rectangle R(int x,int y,int w,int h){return new Rectangle(D(x),D(y),D(w),D(h));}
 static readonly Bitmap letters=(Bitmap)LoadSkin("Yozora.letters"),choice=(Bitmap)LoadSkin("Yozora.choice");
 static void Quality(Graphics g){
  g.InterpolationMode=InterpolationMode.HighQualityBicubic;g.PixelOffsetMode=PixelOffsetMode.HighQuality;
  g.SmoothingMode=SmoothingMode.AntiAlias;g.CompositingQuality=CompositingQuality.HighQuality;
 }
 void TextArt(Graphics g,int idx,int cx,int cy,float opacity=1){
  Rectangle b=Boxes[idx];
  int w=(int)Math.Round(b.Width*scale/2),h=(int)Math.Round(b.Height*scale/2);
  var target=new Rectangle(cx-w/2,cy-h/2,w,h);
  if(opacity==1)g.DrawImage(words,target,b,GraphicsUnit.Pixel);
  else using(var a=Fade(opacity))g.DrawImage(words,target,b.X,b.Y,b.Width,b.Height,GraphicsUnit.Pixel,a);
 }
 static ImageAttributes Fade(float alpha){
  var t=new ColorMatrix();t.Matrix33=alpha;
  var v=new ImageAttributes();v.SetColorMatrix(t);return v;
 }
 float Measure(string text,float size){
  float total=0;
  foreach(char c in text){int i=Chars.IndexOf(c);total+=(i<0?67:Advance[i])*size/73f;}
  return total;
 }
 void Line(Graphics g,string text,Rectangle cell,float size,bool center){
  float s=scale*size;
  if(!center&&Measure(text,s)>cell.Width){
   string original=text;
   int end=original.LastIndexOf('\\');
   if(end>2){
    for(int cut=original.LastIndexOf('\\',end-1);cut>=2;cut=original.LastIndexOf('\\',cut-1)){
     string candidate=original.Substring(0,cut)+"\\…"+original.Substring(end);
     if(Measure(candidate,s)<=cell.Width){text=candidate;break;}
    }
   }
   if(text==original){
    for(int i=text.Length/2;i>1;i--){
     string t=text.Substring(0,i)+"…"+text.Substring(text.Length-i);
     if(Measure(t,s)<=cell.Width){text=t;break;}
    }
   }
  }
  float w=Measure(text,s);
  if(w>cell.Width)s*=cell.Width/w;
  float x=cell.X+(center?(cell.Width-Measure(text,s))*.5f:0),y=cell.Y+(cell.Height-s)/2f;
  foreach(char c in text){
   int i=Chars.IndexOf(c);
   float adv=(i==-1?67:Advance[i])*s/73;
   if(!Char.IsWhiteSpace(c)){
    if(i>=0)g.DrawImage(letters,new RectangleF(x+(adv-s)/2,y,s,s),new RectangleF(i%16*73,i/16*73,73,73),GraphicsUnit.Pixel);
    else using(var font=new Font("Noto Serif SC",s*.84f,FontStyle.Regular,GraphicsUnit.Pixel))
     g.DrawString(c.ToString(),font,Brushes.White,x,y,StringFormat.GenericTypographic);
   }
   x+=adv;
  }
 }
 void Diamond(Graphics g,float x,float y,float r,Color ink,bool solid){
  var pts=new[]{new PointF(x,y-r),new PointF(x+r,y),new PointF(x,y+r),new PointF(x-r,y)};
  if(solid)using(var b=new SolidBrush(ink))g.FillPolygon(b,pts);
  else using(var p=new Pen(ink,Math.Max(1,scale)))g.DrawPolygon(p,pts);
 }
 void Rule(Graphics g,int left,int right,int y){
  using(var pen=new Pen(Color.FromArgb(128,127,200,206),Math.Max(1,scale*.78f)))
   g.DrawLine(pen,D(left),D(y),D(right),D(y));
 }
 internal sealed class HintButton:Button {
  readonly Setup form;readonly int id;bool hover,down;
  internal HintButton(Setup parent,string title,int k,int x,int y,int w,int h){
   form=parent;id=k;Text=title;TabStop=true;AccessibleName=title;FlatStyle=FlatStyle.Flat;
   SetStyle(ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.AllPaintingInWmPaint|ControlStyles.Opaque,true);
   UseVisualStyleBackColor=false;BackColor=parent.BackColor;Cursor=Cursors.Hand;
   FlatAppearance.BorderSize=0;
   Bounds=parent.R(x,y,w,h);parent.Controls.Add(this);
  }
  protected override void OnMouseEnter(EventArgs e){base.OnMouseEnter(e);hover=true;Invalidate();}
  protected override void OnMouseLeave(EventArgs e){base.OnMouseLeave(e);hover=down=false;Invalidate();}
  protected override void OnMouseDown(MouseEventArgs e){base.OnMouseDown(e);down=e.Button==MouseButtons.Left;Invalidate();}
  protected override void OnMouseUp(MouseEventArgs e){base.OnMouseUp(e);down=false;Invalidate();}
  protected override void OnEnabledChanged(EventArgs e){
   if(!Enabled)hover=down=false;
   base.OnEnabledChanged(e);Invalidate();
  }
  protected override void OnMouseCaptureChanged(EventArgs e){
   base.OnMouseCaptureChanged(e);if(!Capture&&down){down=false;Invalidate();}
  }
  protected override void OnGotFocus(EventArgs e){base.OnGotFocus(e);Invalidate();}
  protected override void OnLostFocus(EventArgs e){base.OnLostFocus(e);Invalidate();}
  protected override void OnPaint(PaintEventArgs e){
   Graphics g=e.Graphics;form.PaintBase(g,Left,Top);Quality(g);bool on=Enabled&&(hover||Focused&&ShowFocusCues);
   float opacity=Enabled?1f:.44f;
   if(id==25){
    form.TextArt(g,id,Width/2,Height/2,on?1f:Enabled?.87f:.66f);
    if(on)form.Rule(g,22,122,29);
    return;
   }
   if(id<0){
    float s=form.scale,x=Width/2f,y=Height/2f;float radius=14*s;
    using(var b=new SolidBrush(on?Color.FromArgb(222,34,111,127):Color.FromArgb(184,8,48,63)))
     g.FillEllipse(b,x-radius,y-radius,2*radius,2*radius);
    using(var pen=new Pen(on?Color.White:Color.FromArgb(168,145,218,221),Math.Max(1,s*.95f)))
     g.DrawEllipse(pen,x-radius,y-radius,2*radius,2*radius);
    using(var pen=new Pen(Color.FromArgb((int)(245*opacity),215,246,247),1.55f*s)){
     pen.StartCap=pen.EndCap=LineCap.Round;float a=5*s;
     if(id==-1){g.DrawLine(pen,x-a,y-a,x+a,y+a);g.DrawLine(pen,x+a,y-a,x-a,y+a);}
     else g.DrawLine(pen,x-a,y+s*2,x+a,y+s*2);
    }
    return;
   }
   // Use the matching single-height selection artwork for every action.
   // All three states include their own outline, corner ornaments and shadow.
   bool pressed=Enabled&&down;
   int sy=pressed?824:on?504:184;
   int h=Height,cap=Math.Min(Width/4,(int)Math.Round(h*.68));
   int[] sx={46,136,1774,1863},dx={0,cap,Width-cap,Width};
   using(var a=Fade(opacity)){
    a.SetWrapMode(WrapMode.TileFlipXY);
    for(int z=0;z<3;z++){
     Rectangle part=new Rectangle(dx[z],0,dx[z+1]-dx[z],h);
     g.DrawImage(choice,part,sx[z],sy,sx[z+1]-sx[z],132,GraphicsUnit.Pixel,a);
    }
   }
   form.TextArt(g,id,Width/2,Height/2+(pressed?form.D(1):0),opacity);
  }
 }
 internal sealed class ChapterBox:CheckBox{
  readonly Setup form;bool hover;
  internal ChapterBox(Setup f){
   form=f;Text=AccessibleName="安装澄空版的四张章节标题图";AutoSize=false;Cursor=Cursors.Hand;
   SetStyle(ControlStyles.UserPaint|ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.Opaque,true);
   UseVisualStyleBackColor=false;BackColor=f.BackColor;Bounds=f.R(66,243,415,44);Checked=true;f.Controls.Add(this);
  }
  protected override void OnMouseEnter(EventArgs e){base.OnMouseEnter(e);hover=true;Invalidate();}
  protected override void OnMouseLeave(EventArgs e){base.OnMouseLeave(e);hover=false;Invalidate();}
  protected override void OnPaint(PaintEventArgs e){
   Graphics g=e.Graphics;form.PaintBase(g,Left,Top);Quality(g);float s=form.scale,y=Height/2f,x=13*s;
   bool lit=Enabled&&(hover||Focused&&ShowFocusCues);
   Color ink=lit?Color.White:Enabled?mint:Color.FromArgb(145,183,214,218);
   form.Diamond(g,x,y,11*s,ink,false);
   if(Checked)form.Diamond(g,x,y,6*s,ink,true);
   form.TextArt(g,5,form.D(36)+(int)Math.Round(Boxes[5].Width*s/4),Height/2,Enabled?1f:.7f);
  }
 }
 bool credits;
 string issue="";
 readonly HintButton about;
 void CreditsPage(Graphics g){
  Rule(g,66,290,174);Rule(g,554,778,174);
  Diamond(g,D(299),D(174),D(3),ice,false);Diamond(g,D(545),D(174),D(3),ice,false);
  TextArt(g,26,D(422),D(174));
  int[] labels={27,29,47,31,33,35,37,42};
  for(int i=0;i<labels.Length;i++){
   int y=203+27*i;
   int l=labels[i];
   TextArt(g,l,D(283)-(int)Math.Round(Boxes[l].Width*scale/4),D(y));
   Diamond(g,D(307),D(y),D(2),ice,true);
   TextArt(g,l+1,D(332)+(int)Math.Round(Boxes[l+1].Width*scale/4),D(y));
  }
  Rule(g,66,778,416);
  TextArt(g,39,D(422),D(517));
 }
 void Credits(bool on){
  credits=on;
  browse.Visible=check.Visible=verify.Visible=install.Visible=restore.Visible=about.Visible=!on;
  tips.SetToolTip(this,"");pathTip=false;
  back.Bounds=on?R(435,436,222,50):R(435,432,222,50);
  licenses.Visible=on;
  back.Visible=on;
  if(on){
   back.Focus();AccessibleDescription="双语版制作 林雕。简中翻译 澄空汉化组。繁中译文 Steam 官方。注音与词典参考 《魔夜读本》v1.2。外来语参考 EDRDG 的 JMdict，词典数据采用 CC BY-SA 4.0。";
  }else{AccessibleDescription="";about.Focus();}
  Invalidate();
 }

 readonly HintButton back,copy;
 string[] IssueLines(float font){
  var lines=new List<string>();
  float limit=D(664);
  foreach(var paragraph in issue.Replace("\r","").Split('\n')){
   string line="";
   foreach(char c in paragraph){
    if(line.Length>0&&Measure(line+c,font*scale)>limit){
     int cut=line.LastIndexOf('\\')+1;
     if(cut<line.Length/2)cut=line.LastIndexOf(' ')+1;
     if(cut<line.Length/2)cut=line.Length;
     lines.Add(line.Substring(0,cut).TrimEnd());line=line.Substring(cut);

    }
    line+=c;
   }
   if(line.Length>0)lines.Add(line);
  }
  return lines.ToArray();
 }
 void ErrorPage(Graphics g){
  Rule(g,66,290,174);Rule(g,554,778,174);
  Diamond(g,D(299),D(174),D(3),ice,false);Diamond(g,D(545),D(174),D(3),ice,false);
  TextArt(g,23,D(422),D(174));
  using(var b=new SolidBrush(Color.FromArgb(96,1,24,39)))g.FillRectangle(b,R(66,207,712,176));
  float size=19;
  var lines=IssueLines(size);
  while(lines.Length>5&&size>15){size-=1;lines=IssueLines(size);}
  int step=(int)size+9,limit=Math.Min(lines.Length,6),top=295-step*limit/2;
  for(int i=0;i<limit;i++){
   string line=i==5&&lines.Length>6?"…":lines[i];
   Line(g,line,R(90,top+i*step,664,step),size,true);
  }
  Line(g,message,R(55,388,734,31),16,true);
  TextArt(g,24,D(422),D(517));
 }
 void Details(string text){
  issue=text??"";
  bool modal=issue.Length>0;
  back.Visible=copy.Visible=modal;about.Visible=!modal;
  browse.Visible=check.Visible=verify.Visible=install.Visible=restore.Visible=!modal;
  tips.SetToolTip(this,"");pathTip=false;
  if(modal){
   message="";back.Focus();AccessibleDescription=issue;
  }else{
   EnableState();
   Status(0,hasRecord?"请核对当前文件，确认备份后再还原。":"请核对目录和原包，然后再次检查文件。",false);
   if(verify.Enabled)verify.Focus();else browse.Focus();
   AccessibleDescription="";
  }
  Invalidate();
 }


 protected override void OnPaintBackground(PaintEventArgs e){
  PaintBase(e.Graphics,0,0);
 }
 void DrawSkin(Graphics g){
  g.Clear(Color.FromArgb(1,20,39));Quality(g);
  int[] x={25,148,782,903},y={10,115,204,307};
  int[] ax={0,D(122),ClientSize.Width-D(122),ClientSize.Width},ay={0,D(104),ClientSize.Height-D(104),ClientSize.Height};
  for(int i=0;i<3;i++)for(int j=0;j<3;j++){
   var r=Rectangle.FromLTRB(ax[i],ay[j],ax[i+1],ay[j+1]);
   g.DrawImage(frame,r,Rectangle.FromLTRB(x[i],y[j],x[i+1],y[j+1]),GraphicsUnit.Pixel);
  }
  using(var b=new LinearGradientBrush(R(0,0,844,568),Color.FromArgb(2,0,19,33),Color.FromArgb(68,0,21,36),90f))
   g.FillRectangle(b,R(9,9,826,550));
 }
 protected override void OnPaint(PaintEventArgs e){
  Graphics g=e.Graphics;Quality(g);
  TextArt(g,0,D(422),D(42));Rule(g,185,245,42);Rule(g,599,659,42);
  Diamond(g,D(253),D(42),D(3),ice,true);Diamond(g,D(591),D(42),D(3),ice,true);
  int introWidth=(int)Math.Round(Boxes[1].Width*scale/2),captionWidth=(int)Math.Round(Boxes[2].Width*scale/2);
  int mark=(ClientSize.Width+introWidth-captionWidth)/2,space=D(20);
  TextArt(g,1,mark-space-(introWidth+1)/2,D(86));TextArt(g,2,mark+space+captionWidth/2,D(86));
  Diamond(g,mark,D(86),D(5),ice,false);Diamond(g,mark,D(86),D(2),ice,true);
  TextArt(g,13,D(422),D(126));
  if(issue.Length>0){ErrorPage(g);return;}
  if(credits){if(docIndex>=0)PaintDocument(g);else CreditsPage(g);return;}
  TextArt(g,3,D(103),D(172));Rule(g,168,778,172);Diamond(g,D(159),D(172),D(3),ice,false);
  using(var b=new SolidBrush(Color.FromArgb(150,0,24,41)))g.FillRectangle(b,R(65,198,567,40));
  using(var pen=new Pen(Color.FromArgb(148,122,201,208),Math.Max(1,scale*.75f)))
   g.DrawRectangle(pen,R(65,198,567,40));
  if(folder.Length==0)TextArt(g,20,D(238),D(218));
  else Line(g,folder,R(77,198,542,40),16.6f,false);
  int sizeLabel=hasRecord?19:check.Checked?17:18;
  TextArt(g,sizeLabel,D(778)-(int)(Boxes[sizeLabel].Width*scale/4),D(265));
  Rule(g,66,778,299);
  for(int i=0;i<3;i++){
   int x=186+i*236;
   int cap=i==2?58:48;
   using(var b=new SolidBrush(Color.FromArgb(95,7,35,48)))g.FillRectangle(b,R(x-69,318,cap,29));
   using(var pen=new Pen(Color.FromArgb(130,108,183,196),Math.Max(1,scale*.75f)))g.DrawRectangle(pen,R(x-69,318,cap,29));
   TextArt(g,14+i,D(x-69+cap/2),D(333));TextArt(g,9+i,D(x+cap-18),D(333));
   if(i<2)Diamond(g,D(x+118),D(332),D(3),Color.FromArgb(130,180,229,232),true);
  }
  Rule(g,66,778,365);
  Line(g,message,R(58,378,728,37),19,true);
  if(progress>0&&busy){
   using(var b=new SolidBrush(Color.FromArgb(9,48,65)))g.FillRectangle(b,R(108,420,628,3));
   using(var b=new SolidBrush(mint))g.FillRectangle(b,R(108,420,(int)(6.28*progress),3));
  }
  TextArt(g,40,D(235),D(521));
  Diamond(g,D(339),D(521),D(2),ice,true);
  TextArt(g,41,D(458),D(521));
  Diamond(g,D(577),D(521),D(2),ice,true);
 }
 protected override void OnMouseDown(MouseEventArgs e){
  if(e.Button==MouseButtons.Left&&e.Y<D(153)){
   ReleaseCapture();SendMessage(Handle,0x00A1,new IntPtr(2),IntPtr.Zero);
  }else base.OnMouseDown(e);
 }
 protected override bool ProcessCmdKey(ref Message m,Keys k){
  if(docIndex>=0){
   if(k==Keys.Escape){ShowDocument(-1);return true;}
   if(k==Keys.Left&&docIndex>0){ShowDocument(docIndex-1);return true;}
   if(k==Keys.Right&&docIndex+1<noticeTitle.Count){ShowDocument(docIndex+1);return true;}
  }
  if(k==Keys.Escape){if(credits)Credits(false);else if(issue.Length>0)Details("");else if(!busy)Close();return true;}
  return base.ProcessCmdKey(ref m,k);
 }
 [DllImport("user32.dll")]static extern bool ReleaseCapture();
 [DllImport("user32.dll")]static extern IntPtr SendMessage(IntPtr hwnd,uint msg,IntPtr a,IntPtr b);
 [DllImport("user32.dll")]static extern uint GetDpiForSystem();
 internal Setup(){
  Text="魔法使之夜　日中双语补丁   |   Yozora 1.1.0";
  StartPosition=FormStartPosition.CenterScreen; FormBorderStyle=FormBorderStyle.None;
  MaximizeBox=false;MinimizeBox=true;ShowIcon=false;
  AutoScaleMode=AutoScaleMode.None;DoubleBuffered=true;BackColor=Color.FromArgb(3,31,49);
  var d=Screen.PrimaryScreen.WorkingArea;
  float dpi=1;try{dpi=GetDpiForSystem()/96f;}catch(EntryPointNotFoundException){using(Graphics g=Graphics.FromHwnd(IntPtr.Zero))dpi=g.DpiX/96f;}
  scale=Math.Min(Math.Min((d.Width-28)/844f,(d.Height-32)/568f),Math.Min(2.0f,dpi));
  ClientSize=new Size(D(844),D(568));int r=D(19);
  using(var outline=new GraphicsPath()){
   outline.AddArc(0,0,r,r,180,90);outline.AddArc(Width-r,0,r,r,270,90);
   outline.AddArc(Width-r,Height-r,r,r,0,90);outline.AddArc(0,Height-r,r,r,90,90);
   outline.CloseFigure();Region=new Region(outline);
  }
  backdrop=new Bitmap(ClientSize.Width,ClientSize.Height,PixelFormat.Format32bppRgb);
  using(var canvas=Graphics.FromImage(backdrop))DrawSkin(canvas);
  browse=new HintButton(this,"选择目录",4,636,195,150,45);
  browse.Click+=delegate{
   using(OpenFileDialog dlg=new OpenFileDialog()){
    dlg.Title="选择 Steam 原版 WoH.exe";dlg.Filter="魔法使之夜 (WoH.exe)|WoH.exe";dlg.CheckFileExists=true;dlg.RestoreDirectory=true;
    if(Directory.Exists(folder))dlg.InitialDirectory=folder;
    if(dlg.ShowDialog(this)==DialogResult.OK){
     folder=Path.GetDirectoryName(dlg.FileName);
     Status(0,"已选择游戏目录。安装前会检查版本和原包。",false);EnableState();
    }
   }
  };
  check=new ChapterBox(this);check.CheckedChanged+=delegate{if(!hasRecord)freshChapterChoice=check.Checked;Invalidate(R(50,241,736,50));};
  verify=new HintButton(this,"检查文件",8,64,446,222,48);
  install=new HintButton(this,"安装补丁",6,297,441,250,58);
  restore=new HintButton(this,"还原原版",7,558,446,222,48);
  back=new HintButton(this,"返回",21,435,432,222,50);back.Visible=false;
  copy=new HintButton(this,"复制详情",22,187,432,222,50);copy.Visible=false;
  about=new HintButton(this,"制作与致谢",25,600,503,144,36);
  about.Click+=delegate{Credits(true);};
  tips.SetToolTip(about,"查看制作人员和参考项目");
  InitDocuments();
  back.Click+=delegate{if(docIndex>=0)ShowDocument(-1);else if(credits)Credits(false);else Details("");};
  copy.Click+=delegate{
   try{Clipboard.SetText(issue);message="详情已复制。";}
   catch{message="暂时无法写入剪贴板，请稍后再试。";}
   Invalidate(R(55,388,734,31));
  };
  mini=new HintButton(this,"最小化",-2,736,20,40,41);
  close=new HintButton(this,"关闭",-1,778,20,40,41);
  close.Click+=delegate{if(!busy)Close();};mini.Click+=delegate{WindowState=FormWindowState.Minimized;};
  tips.SetToolTip(close,"关闭  Esc");tips.SetToolTip(mini,"最小化");tips.SetToolTip(browse,"选择 Steam 目录中的 WoH.exe");
  install.Click+=delegate{Run("install");};verify.Click+=delegate{Run("verify");};restore.Click+=delegate{Run("restore");};
  folder=Find();EnableState();
  Status(0,folder==""?"请选择 Steam 游戏目录中的 WoH.exe。":hasRecord?"检测到补丁记录。升级请先点「还原原版」，再点「安装补丁」。":"请先退出游戏。简中采用澄空译文，繁中沿用 Steam 官方译文。",false);
  FormClosing+=delegate(object sender,FormClosingEventArgs e){if(busy&&e.CloseReason==CloseReason.UserClosing)e.Cancel=true;};
 }
 void EnableState(){
  bool game=Directory.Exists(folder);
  hasRecord=game&&File.Exists(Path.Combine(folder,Patch.Backup,Patch.RecordName));
  about.Enabled=close.Enabled=browse.Enabled=!busy;check.Enabled=install.Enabled=!busy&&game&&!hasRecord;
  verify.Enabled=!busy&&game;restore.Enabled=!busy&&hasRecord;
  if(!hasRecord)check.Checked=freshChapterChoice;
  if(hasRecord){
   try{
    var record=new FileInfo(Path.Combine(folder,Patch.Backup,Patch.RecordName));
    if(record.Length<4096 && (record.Attributes&FileAttributes.ReparsePoint)==0){
     string[] lines=File.ReadAllLines(record.FullName);if(lines.Length>2)check.Checked=lines[2]=="3";
    }
   }catch{}
  }
  tips.SetToolTip(this,"");Invalidate();
 }
 bool pathTip;
 protected override void OnMouseMove(MouseEventArgs e){
  base.OnMouseMove(e);
  bool show=!credits&&issue.Length==0&&R(65,198,567,40).Contains(e.Location)&&Measure(folder,16.6f)>542;
  if(pathTip!=show){pathTip=show;tips.SetToolTip(this,show?folder:"");}
 }
 protected override void Dispose(bool disposing){
  if(disposing){tips.Dispose();if(backdrop!=null)backdrop.Dispose();}
  base.Dispose(disposing);
 }
 void Status(int n,string text,bool bad){
  progress=n;message=text;Invalidate(R(46,375,754,56));
 }


 void Run(string verb){
  if(busy)return;
  bool chapters=check.Checked;
  string path=folder;
  busy=true;EnableState();Status(2,"正在检查游戏目录…",false);
  ThreadPool.QueueUserWorkItem(delegate{
   string message;bool error=false;
   try{
    var p=new Patch(path,(n,s)=>BeginInvoke(new Action(()=>Status(n,s,false))));
    message=p.Run(verb,chapters);
   }catch(UnauthorizedAccessException){error=true;message="无法读写游戏目录。请确认目录权限，并退出正在使用这些文件的程序。";}
    catch(Exception ex){error=true;message=ex.Message;}
   BeginInvoke(new Action(delegate{
    busy=false;EnableState();Status(error?0:100,message.Split('\n')[0],error);
    if(error)Details(message);
   }));
  });
 }
 [DllImport("user32.dll")]static extern bool SetProcessDPIAware();
 [STAThread]static int Main(string[] argv){
  SetProcessDPIAware();Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
  Application.Run(new Setup());return 0;
 }
}
