using System;
using System.Collections.Generic;
using System.IO;
using System.Drawing;
using System.Reflection;
using System.Text;
using System.IO.Compression;
using System.Windows.Forms;

internal sealed partial class Setup {
 readonly List<string> noticeTitle=new List<string>();
 readonly List<string> noticeText=new List<string>();
 HintButton licenses,prevDoc,nextDoc;
 DocumentView reader;
 int docIndex=-1;

 void InitDocuments() {
  using(Stream s=Assembly.GetExecutingAssembly().GetManifestResourceStream("Yozora.notices"))
  using(var z=new ZipArchive(s,ZipArchiveMode.Read)) {
   foreach(var e in z.Entries){
    noticeTitle.Add(Path.GetFileNameWithoutExtension(e.Name));
    using(var input=new StreamReader(e.Open(),Encoding.UTF8,true)){
     noticeText.Add(input.ReadToEnd().Replace("\r\n","\n").Trim());
    }
   }
  }
  licenses=new HintButton(this,"资料与许可",44,187,436,222,50);
  prevDoc=new HintButton(this,"上一份",45,82,442,199,46);
  nextDoc=new HintButton(this,"下一份",46,563,442,199,46);
  licenses.Visible=prevDoc.Visible=nextDoc.Visible=false;
  licenses.Click+=delegate{ShowDocument(0);};
  prevDoc.Click+=delegate{ShowDocument(docIndex-1);};
  nextDoc.Click+=delegate{ShowDocument(docIndex+1);};
  tips.SetToolTip(licenses,"离线查看来源、署名与数据许可");
  tips.SetToolTip(prevDoc,"上一份资料  ←");
  tips.SetToolTip(nextDoc,"下一份资料  →");
 }
 void OpenReader(){
  if(reader!=null)return;
  reader=new DocumentView(this);
  reader.Bounds=R(76,210,691,202);
  reader.Visible=false;Controls.Add(reader);
 }
 void ShowDocument(int index){
  bool active=index>=0;
  if(index>=noticeText.Count||!credits)return;
  if(active)OpenReader();
  docIndex=index;
  licenses.Visible=!active;
  prevDoc.Visible=nextDoc.Visible=active;
  back.Bounds=active?R(322,442,200,46):R(435,436,222,50);
  if(active){
   reader.Text=noticeText[index];
   reader.AccessibleName=noticeTitle[index];
   reader.ScrollTo(0);reader.Visible=true;reader.Focus();
   prevDoc.Enabled=index>0;nextDoc.Enabled=index+1<noticeText.Count;
  }else{
   if(reader!=null)reader.Visible=false;
   licenses.Focus();
  }
  Invalidate();
 }
 void PaintDocument(Graphics g){
  Rule(g,66,179,174);Rule(g,665,778,174);
  Diamond(g,D(189),D(174),D(3),ice,false);Diamond(g,D(655),D(174),D(3),ice,false);
  Line(g,noticeTitle[docIndex],R(199,156,446,36),22,true);
  using(var b=new SolidBrush(Color.FromArgb(6,37,51)))g.FillRectangle(b,R(65,203,714,217));
  using(var p=new Pen(Color.FromArgb(108,139,207,211),Math.Max(1,scale*.75f)))g.DrawRectangle(p,R(65,203,714,217));
  Line(g,String.Format("资料与许可    {0:D2}  /  {1:D2}     ·     滚轮阅读，左右键切换，Esc 返回",docIndex+1,noticeText.Count),R(76,501,692,32),16,true);
 }
}