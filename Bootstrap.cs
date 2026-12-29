// Personal package builder, using only the .NET Framework libraries in Windows.
// Everything needed to reproduce the tool is in this repository.
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Windows.Forms;
using System.Security.Cryptography;
using System.Net;
using System.Threading;
[assembly: AssemblyTitle("Yozora 本地生成器")]
[assembly: AssemblyProduct("Yozora")]
[assembly: AssemblyCompany("林雕")]
[assembly: AssemblyFileVersion("1.1.0.0")]
[assembly: AssemblyVersion("1.1.0.0")]
class Builder {
 const string Name="Yozora-Setup-1.1.0-win-x64.exe";
 static readonly string Root=AppDomain.CurrentDomain.BaseDirectory;
 static readonly string Cache=Path.Combine(Root,"Yozora-Cache");
 static string Work,Src,Runtime;
 static bool batch,offline;
 static string Field(string[] a,string key) {
  int pos=Array.IndexOf(a,key);
  return pos<0?"":Path.GetFullPath(a[pos+1]);
 }
 static string Choose(string path,string title,string entry,bool file) {
  if(path.Length!=0) {
   if(!file&&File.Exists(path))path=Path.GetDirectoryName(path);
   if(!File.Exists(file?path:Path.Combine(path,entry)))throw new IOException("未找到 "+entry);
   return path;
  }
  if(batch)throw new IOException("缺少参数　"+entry);
  using(var d=new OpenFileDialog()){
   d.Title=title;d.CheckFileExists=true;d.Multiselect=false;
   d.Filter=entry+"|"+entry+"|所有文件|*.*";
   d.FileName=entry;
   d.RestoreDirectory=true;
   if(d.ShowDialog()!=DialogResult.OK)throw new OperationCanceledException("已取消，未更改游戏。");
   return file?d.FileName:Path.GetDirectoryName(d.FileName);
  }
 }
 static string Sha(string path) {
  using(var crypto=SHA256.Create())using(var fs=File.OpenRead(path))
   return BitConverter.ToString(crypto.ComputeHash(fs)).Replace("-","").ToLowerInvariant();
 }
 static string Under(string root,string rel) {
  string path=Path.GetFullPath(Path.Combine(root,rel));
  if(!path.StartsWith(Path.GetFullPath(root).TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase))
   throw new IOException("资料路径异常。");
  return path;
 }
 static void CheckPath(string p) {
  if((File.GetAttributes(p)&FileAttributes.ReparsePoint)!=0)throw new IOException("请使用普通目录或文件　"+p);
 }
 static void Extract(Stream data,string output) {
  using(var archive=new ZipArchive(data,ZipArchiveMode.Read)){
   foreach(var e in archive.Entries){
    string p=Under(output,e.FullName);
    if(e.Name.Length==0){Directory.CreateDirectory(p);continue;}
    Directory.CreateDirectory(Path.GetDirectoryName(p));
    using(Stream src=e.Open())using(Stream dst=new FileStream(p,FileMode.CreateNew,FileAccess.Write))src.CopyTo(dst);
   }
  }
 }
 static string Acquire(string url,string sha,string nm) {
  string f=Under(Cache,sha);
  if(File.Exists(f)){
   CheckPath(f);
   if(Sha(f)!=sha)throw new IOException("缓存校验失败，请检查　"+f);
   Console.WriteLine("  使用已校验的缓存　"+nm);
   return f;
  }
  if(offline)throw new IOException("离线缓存缺少　"+nm);
  string temp=Under(Cache,Guid.NewGuid().ToString("N")+".download");
  Console.WriteLine("  获取　"+nm+"　"+new Uri(url).Host);
  try {
   for(int i=0;i<3;i++){
    try{
     using(var c=new WebClient()){c.Headers["User-Agent"]="Yozora-local-builder/1.0";c.DownloadFile(url,temp);}
     if(Sha(temp)!=sha)throw new InvalidDataException(nm+" 校验不符，已停止。");
     File.Move(temp,f);return f;
    }catch(WebException failure){
     if(i==2)throw new IOException(nm+" 下载失败，请检查 "+new Uri(url).Host+" 的连接。下次会复用已校验的缓存。\n"+failure.Message);
     Console.WriteLine("  连接中断，正在重试　"+nm);
     Thread.Sleep(1300*(i+1));
    }
   }
   throw new IOException("无法获取　"+nm);
  }finally{if(File.Exists(temp)) File.Delete(temp);}
 }
 static string Dependencies(string font) {
  Directory.CreateDirectory(Cache);CheckPath(Cache);
  ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
  foreach(string s in File.ReadAllLines(Path.Combine(Src,"downloads.tsv"),Encoding.UTF8)){
   if(String.IsNullOrWhiteSpace(s))continue;
   string[] v=s.Split('\t');
   string name=v[0],dest=v[1],sha=v[2],url=v[3];
   if(dest=="font"&&File.Exists(font))continue;
   string cached=Acquire(url,sha,name);
   if(dest=="runtime"){
    using(var f=File.OpenRead(cached))Extract(f,Runtime);
   }else if(dest=="font")font=cached;
   else {
    string p=Under(Src,dest);
    Directory.CreateDirectory(Path.GetDirectoryName(p));File.Copy(cached,p);
   }
  }
  File.WriteAllText(Path.Combine(Runtime,"python313._pth"),"python313.zip\r\n.\r\n..\\src\r\n",Encoding.ASCII);
  return font;
 }
 // Only retrieve upstream releases when the player explicitly chooses this option.
 static void ReferencePacks(out string chs,out string reader) {
  string tar=Path.Combine(Environment.SystemDirectory,"tar.exe");
  if(!File.Exists(tar))throw new IOException("系统缺少 tar.exe。请改用 2，选择已解压的两个资料包。");
  Directory.CreateDirectory(Cache);CheckPath(Cache);
  ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
  string release=Acquire("https://github.com/kurikomoe/WoH_CHS/releases/download/v2.0.0/WoH_CHS-2.0.0-x64.7z",
   "a4be98d095176a1e55ea3ca07f8f91979d8f8b6a5e4bca0b77846b4da18546d9","KurikoMoe / WoH_CHS 2.0.0");
  chs=Directory.CreateDirectory(Under(Work,"Sumisora")).FullName;
  var t=new ProcessStartInfo(tar,"-xf \""+release+"\" -C \""+chs+"\" fonts chapters");
  t.WorkingDirectory=Work;t.UseShellExecute=false;t.CreateNoWindow=true;
  using(Process proc=Process.Start(t)) {
   proc.WaitForExit();
   if(proc.ExitCode!=0||!File.Exists(Path.Combine(chs,@"fonts\remapped.txt")))
    throw new IOException("系统 tar 无法打开这个 7z 包。请改用 2，选择已解压的资料包。");
  }
  string rd=Acquire("https://github.com/cerveth07/mahoyo-reader/releases/download/v1.2/Mahoyo-Reader-Windows-Full.zip",
   "eca21d0ade3ce2ea950c9e8612a560b9c9c1d28ecc504b317770113d4d7638d8","cerveth07 / 魔夜读本 v1.2");
  // Treat the reader installer as data, never run it.
  reader=Under(Work,"Reader.source");
  using(var f=File.OpenRead(rd))using(var zip=new ZipArchive(f,ZipArchiveMode.Read)){
   var entry=zip.GetEntry("魔夜读本安装器.exe");
   if(entry==null||entry.Length!=53075968)throw new IOException("没有找到指定版本的读本资料。");
   using(Stream input=entry.Open())using(Stream output=new FileStream(reader,FileMode.CreateNew,FileAccess.Write))input.CopyTo(output);
  }
 }
 static int Run(string[] args){
  batch=args.Contains("--batch");offline=args.Contains("--offline");
  if(args.Contains("--help")){
   Console.WriteLine("--batch --game <原版目录> (--fetch | --chs <WoH_CHS 目录> --reader <读本安装器>) [--font <Noto Serif SC 可变字体>] [--offline]");return 0;
  }
  bool fetch=args.Contains("--fetch");
  if(fetch&&(args.Contains("--chs")||args.Contains("--reader")))throw new IOException("请在自动获取与指定本地资料之间选一种方式。");
  Console.WriteLine("\n  魔法使之夜　·　日中双语补丁　/　Yozora 1.1.0\n  双语版制作　林雕　　　简中翻译　澄空汉化组　　　繁中译文　Steam 原版\n");
  Console.WriteLine("这是供开发者从源码重建离线安装器的工具。不会运行其他补丁，也不会向游戏目录写入文件。");
  Console.WriteLine("适用于 Steam Windows x64 版　Build 27223256。");
  Console.WriteLine("首次构建需要联网下载约 185 至 210 MB 的工具、字体和对照底稿，每项均核对 SHA-256。");
  Console.WriteLine("缓存保存在生成器旁的 Yozora-Cache。仅源码构建建议预留 3 GB 临时空间。玩家请直接下载 Setup。\n");
  if(!batch){
   Console.WriteLine("  1　只选择 Steam 原版 WoH.exe，另从 GitHub 获取以下两包，约 62 MB");
   Console.WriteLine("     KurikoMoe / WoH_CHS 2.0.0　与　cerveth07 /《魔夜读本》v1.2");
   Console.WriteLine("  2　依次选择原版游戏、已解压的澄空补丁和读本安装器");
   Console.Write("  Esc　取消\n\n请选择 1 或 2　");
   for(;;){
    ConsoleKey k=Console.ReadKey(true).Key;
    if(k==ConsoleKey.Escape)return 1;
    if(k==ConsoleKey.D1||k==ConsoleKey.NumPad1){fetch=true;break;}
    if(k==ConsoleKey.D2||k==ConsoleKey.NumPad2){fetch=false;break;}
   }
   Console.WriteLine(fetch?"1":"2");
  }
  string game=Choose(Field(args,"--game"),fetch?"选择 Steam 原版游戏中的 WoH.exe":"1 / 3　选择 Steam 原版游戏中的 WoH.exe","WoH.exe",false);
  if(Root.StartsWith(game.TrimEnd('\\')+"\\",StringComparison.OrdinalIgnoreCase))
   throw new IOException("请把生成器放在游戏目录外的独立文件夹里。");
  if(Sha(Path.Combine(game,"WoH.exe"))!="59ba31018c67aa022e78b6e42ab131440bed65f46e1eee645fe159d9b3694482")
   throw new IOException("请选择 Steam 原版 WoH.exe（Build 27223256）。装过替换主程序的补丁时，请先按其说明还原。");
  string chs="",reader="";
  if(!fetch){
   chs=Choose(Field(args,"--chs"),"2 / 3　选择解压后的 WoH_CHS 2.0.0 中的 WoH.exe","WoH.exe",false);
   reader=Choose(Field(args,"--reader"),"3 / 3　选择《魔夜读本》v1.2 安装器","魔夜读本安装器.exe",true);
   if(!File.Exists(Path.Combine(chs,@"fonts\remapped.txt")))throw new IOException("请完整解压澄空补丁，第二步选择解压包内的 WoH.exe。");
  }
  string font=Field(args,"--font");
  if(font=="")font=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Fonts),"NotoSerifSC-VF.ttf");
  else if(!File.Exists(font))throw new IOException("未找到指定的补字字体。");
  string dest=Path.Combine(Root,Name);
  if(File.Exists(dest))throw new IOException("已有同名安装器。请先移到别处保存，然后重新生成。");
  var tmp=Path.GetFullPath(Path.GetTempPath());
  Work=Under(tmp,"Yz-"+Guid.NewGuid().ToString("N").Substring(0,14));
  if(Directory.Exists(Work))throw new IOException("临时目录冲突，请重试。");
  Directory.CreateDirectory(Work);CheckPath(Work);
  try{
   Src=Directory.CreateDirectory(Under(Work,"src")).FullName;
   Runtime=Directory.CreateDirectory(Under(Work,"runtime")).FullName;
   using(Stream z=Assembly.GetExecutingAssembly().GetManifestResourceStream("Yozora.sources"))Extract(z,Src);
   if(fetch)ReferencePacks(out chs,out reader);
   font=Dependencies(font);
   var p=new ProcessStartInfo(Path.Combine(Runtime,"python.exe"),"-X utf8 -u local_build.py");
   p.WorkingDirectory=Src;p.UseShellExecute=false;
   p.EnvironmentVariables["YZ_GAME"]=game;p.EnvironmentVariables["YZ_CHS"]=chs;
   p.EnvironmentVariables["YZ_READER"]=reader;p.EnvironmentVariables["YZ_FONT"]=font;
   p.EnvironmentVariables["YOZORA_ZIG"]=Path.Combine(Runtime,@"ziglang\zig.exe");
   p.EnvironmentVariables["PYTHONUTF8"]="1";
   using(Process child=Process.Start(p)){
    child.WaitForExit();
    if(child.ExitCode!=0)throw new IOException("生成中止。请根据上方提示核对输入文件与当前版本。");
   }
   string built=Under(Src,"release\\"+Name);
   File.Copy(built,dest);
   if(Sha(built)!=Sha(dest))throw new IOException("生成文件校验失败，请勿运行。");
   Console.WriteLine("\n已生成　"+dest+"\n请保留安装器用于还原。分发前请核对数据来源、许可和本地改动。");
   return 0;
  }finally{
   try{
    if(Directory.Exists(Work)&&String.Equals(Path.GetDirectoryName(Work),tmp.TrimEnd('\\'),StringComparison.OrdinalIgnoreCase)&&Path.GetFileName(Work).StartsWith("Yz-")){
     CheckPath(Work);Directory.Delete(Work,true);
    }
   }catch(Exception){Console.WriteLine("临时目录未清空，请在程序退出后检查　"+Work);}
  }
 }
 [STAThread]static int Main(string[] args){
  Console.OutputEncoding=new UTF8Encoding(false);
  try{return Run(args);}
  catch(Exception ex){Console.WriteLine("\n"+ex.Message);return 2;}
  finally{if(!batch&&!args.Contains("--help")){Console.WriteLine("\n按任意键关闭。");Console.ReadKey(true);}}
 }
}
