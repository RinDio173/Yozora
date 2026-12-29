using System;
using System.IO;
using System.IO.Compression;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Reflection;
using System.Diagnostics;
using System.Text;
using System.Threading;
using System.Linq;

internal sealed class Component {
 internal readonly string Name,Before,After;
 internal readonly long Size;
 internal Component(string name,string before,string after,long size){Name=name;Before=before;After=after;Size=size;}
 internal bool Archive { get { return Before.Length!=0; } }
}
internal sealed partial class Patch {
 internal const string Backup = "Yozora.Originals";
 internal const string Signature = "Yozora-v1.1-WoH-27223256";
 internal const string RecordName = "Yozora.txt";
 internal readonly string Dir;
 readonly string store,record;
 readonly Action<int,string> status;
 readonly byte[] buf = new byte[1024*1024];
 readonly HashSet<string> ownedStage = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
 internal Patch(string dir,Action<int,string> onProgress) {
  if(String.IsNullOrWhiteSpace(dir))throw new InvalidOperationException("请先选择 Steam 游戏目录里的 WoH.exe。");
  Dir=Path.GetFullPath(dir.Trim().Trim('"')).TrimEnd('\\','/');
  store=Path.Combine(Dir,Backup);
  record=Path.Combine(store,RecordName);
  status=onProgress;
 }
 static void Need(bool ok,string note){if(!ok)throw new InvalidOperationException(note);}
 static bool Exists(string path) {
  try {
   FileAttributes a=File.GetAttributes(path);
   Need((a&FileAttributes.ReparsePoint)==0,"路径包含链接，未执行文件替换。请使用实际安装目录。\n"+path);
   return true;
  }catch(FileNotFoundException){return false;}catch(DirectoryNotFoundException){return false;}
 }
 static bool NormalFile(string p) {
  if(!Exists(p))return false;
  Need(!Directory.Exists(p),"同名目录占用了补丁文件位置。\n"+p);
  return true;
 }
 string Target(Component c){return Path.Combine(Dir,c.Name);}
 string Original(Component c){return Path.Combine(store,c.Name);}
 string Work(Component c){return Path.Combine(store,c.Name+".stage");}
 string Removed(Component c){return Path.Combine(store,c.Name+".removed");}
 internal bool Installed { get {return NormalFile(record);} }
 internal static string Sha(string path) {
  using(var a=new SHA256CryptoServiceProvider())
  using(var f=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read,1048576,FileOptions.SequentialScan))
   return BitConverter.ToString(a.ComputeHash(f)).Replace("-","");
 }
 static string Digest(string path) {return NormalFile(path)?Sha(path):"";}
 // The allowlist is compiled into the installer. No file name or expected
 // digest is ever taken from an untrusted backup record.
 const string PreviousSignature="Yozora-v1.0-WoH-27223256";
 static Component[] Previous(bool update){
  return new Component[]{
   new Component("data00100.hfa",files[0].Before,"57477B3AC9E1C482D5AEA071BBEC9ECFD019F3D95592B995F644FF0C44785933",74535770L),
   new Component("data00200.hfa",files[1].Before,"80E7B88A81BCC84719C0128751B35E90C2753EDA6AB2576127DA92B4FF65BEBD",5180707L),
   new Component("data02000.hfa",files[2].Before,"B4134DBBD681CA1A2C76A0082E9E7D699429A66344A24234A0F8DAEE74877249",1621745648L),
   new Component("Yozora.bin","",update?"BC55AD0DE2D14C476255CEEA82DB601C67D751369136B7D6333E59CA69B3FAF4":"F4725F0597FCCBFA42498CAB67F7CB839D95EF5E94A2BEB68E33E8CFE580474B",update?278741836L:223195992L),
   new Component("d3d9.dll","",update?"330D9CE79511EF36DA8C4C6AA9901D39357074A463D1AF92F4A9369E64802CC0":"78F3B222FCDFED4F3F3248184A535DFFD045B5891D44A7B9774021943564AB92",update?67584L:65536L)
  };
 }
 // Both v1.1.0 releases use the same signature. Authenticate the first
 // one by all six recorded digests, including its original TC cache.
 static Component[] FirstBilingual(){
  return new Component[]{
   new Component("data00100.hfa","61B9D7D0D7A4F222621FEA87CB8CC35009F01696A9B8758EF1038A531CB4CA2D","AE6A38436BA81179C47AE93302C49A06B1404E8C14FCA313CFDBA1DAA93805CC",107569684L),
   new Component("data00200.hfa","C8F9CF7AB2BE03DD57F80B9AB526B825450A730F453C6FB34B25BA4794DB4E15","F18A877A1699416F946545A34F5D566556ABC6C329C39B0AF9D582EC45CC62E3",6190052L),
   new Component("data02000.hfa","55FED0A9D2B3AEB3139EE55B4477290CB5538BAD459C66178D04ECFB0CF6D1AF","B4134DBBD681CA1A2C76A0082E9E7D699429A66344A24234A0F8DAEE74877249",1621745648L),
   new Component("Yozora.bin","","BC55AD0DE2D14C476255CEEA82DB601C67D751369136B7D6333E59CA69B3FAF4",278741836L),
   new Component("Yozora-TC.bin","","CC2BDF905323DA7415868FB212BDE82B8366E2AAC168E7B3EFE417F205FF1912",269096560L),
   new Component("d3d9.dll","","7201B142DCE91C8354CF6C02723637FF7CF641D000F4138E78BA130139478AF2",70144L),
  };
 }
 static string Journal(Component[] set,bool chapter){
  return (set.Length==6?Signature:PreviousSignature)+"\r\n"+GameHash+"\r\n"+(chapter?"3":"2")+"\r\n"+String.Join("\r\n",set.Select(c=>c.Name+" "+c.After))+"\r\n";
 }
 static string ID(bool chapter){return Journal(files,chapter);}
 static List<Component> Parts(bool chapter){return Include(files,chapter);}
 static List<Component> Include(Component[] set,bool chapter){return set.Where((c,i)=>chapter||i!=2).ToList();}
 string previousVersion="",knownJournal;
 List<Component> ReadRecord(){
  Need(Installed && new FileInfo(record).Length<4096,"未找到有效的补丁备份记录。");
  var id=File.ReadAllText(record,Encoding.ASCII);
  Need(knownJournal==null||knownJournal==id,"备份记录已发生变化，已停止操作。");
  var sets=new[]{files,FirstBilingual(),Previous(true),Previous(false)};
  for(int i=0;i<sets.Length;i++){
   foreach(bool chapter in new[]{true,false}){
    if(id!=Journal(sets[i],chapter))continue;
    knownJournal=id;
    previousVersion=i==0?"":i==1?"1.1.0 初版":i==2?"1.0.1":"1.0.0";
    return Include(sets[i],chapter);
   }
  }
  throw new InvalidOperationException("无法识别这份备份记录。请使用最初安装时的补丁程序。");
 }
 static void Closed(){
  foreach(string nm in new[]{"WoH","WoH.runtime"}){
   foreach(Process p in Process.GetProcessesByName(nm)){
    using(p){Need(p.HasExited,"请先完全退出《魔法使之夜》，再继续操作。");}
   }
  }
 }
 void Basics(bool editing){
  if(editing)Closed();
  Need(Dir.Length<204,"游戏目录过深，请使用更短的 Steam 库路径。");
  Need(Exists(Dir)&&Directory.Exists(Dir),"找不到所选游戏目录。");
  Need(NormalFile(Path.Combine(Dir,"WoH.exe")),"请选择包含 WoH.exe 的游戏目录。");
  if(Exists(store))Need(Directory.Exists(store),"同名文件占用了补丁备份目录。");
 }
 void CheckFresh(List<Component> selected){
  Need(!Exists(store),"已存在 Yozora.Originals 文件夹。请先用对应的安装器检查或还原。");
  Need(Digest(Path.Combine(Dir,"WoH.exe"))==GameHash,"WoH.exe 与 Steam ver 1.2（Build 27223256）原版不符。\n请先还原旧补丁，确认游戏版本。");
  foreach(var c in selected.Where(c=>!c.Archive))
   Need(!NormalFile(Target(c)),c.Name+" 已存在，未覆盖。请先停用或还原其他补丁。");
  foreach(var c in selected.Where(c=>c.Archive)){
   status(5+selected.IndexOf(c)*6,"正在核对原版资源　"+c.Name);
   Need(Digest(Target(c))==c.Before,c.Name+" 缺失或不是本版本的原包。请先备份已有改动，再用 Steam 验证完整性。");
  }
 }
 void CheckBackup(List<Component> selected,bool requireFull) {
  foreach(var c in selected){
   status(5+selected.IndexOf(c)*7,"正在核对当前文件　"+c.Name);
   string now=Digest(Target(c)),orig=Digest(Original(c)),removed=Digest(Removed(c));
   Need(removed==""||removed==c.After,"暂存文件被修改，已停止操作。\n"+Removed(c));
   if(c.Archive) {
    Need(now==c.After||now==c.Before||now=="",c.Name+" 自安装后已被其他版本修改，未覆盖。原备份保留在 "+Backup+"。");
    Need(orig==c.Before||(orig==""&&now==c.Before),"原版备份缺失或校验失败，未改动游戏。\n"+Original(c));
   }else{
    Need(now==""||now==c.After,"发现内容已改变的 "+c.Name+"，将保留原文件。请先核实来源。");
    Need(orig=="","备份目录中存在无法识别的文件。\n"+Original(c));
   }
   Need(removed==""||now!=c.After,"已存在同名还原暂存文件。请检查 "+Backup+" 目录。");
   if(requireFull)Need(now==c.After&&removed=="","安装不完整或曾被 Steam 还原。请点「还原原版」后再安装。");
  }
 }
 void CopyBytes(Stream input,Stream output,long left) {
  while(left>0){
   int n=input.Read(buf,0,(int)Math.Min(buf.Length,left));
   if(n<=0)throw new InvalidDataException("补丁或原包不完整。");
   output.Write(buf,0,n);left-=n;
  }
 }
 void Stage(ZipArchive z,Component c){
  bool tc=c.Name=="Yozora-TC.bin",cache=tc||c.Name=="Yozora.bin";
  ZipArchiveEntry e=z.GetEntry(cache?Path.ChangeExtension(c.Name,".recipe"):c.Name+(c.Archive?".diff":""));
  Need(e!=null,"安装数据缺失。请重新取得完整安装器。");
  using(var s=e.Open())
  using(var output=new FileStream(Work(c),FileMode.CreateNew,FileAccess.Write,FileShare.None,1048576,FileOptions.SequentialScan)) {
   ownedStage.Add(Work(c));
   if(cache){
    var input=new BufferedStream(s,131072);
    OfflineCache.Restore(input,output,c.Size,Work(files[0]),Work(files[1]),tc,step=>{
     status((tc?54:44)+step,(tc?"繁中　":"简中　")+(step==0?"正在读取本机字库":step==1?"正在对齐日文与译文":"正在生成字形、注音和词卡"));
    });
    Need(input.ReadByte()==-1,"排版数据长度异常。");
   }
   else if(!c.Archive)CopyBytes(s,output,c.Size);
   else{
    var reader=new BinaryReader(s,Encoding.ASCII,true);
    Need(reader.ReadUInt32()==0x31464459,"差分数据头错误。");
    using(var orig=new FileStream(Target(c),FileMode.Open,FileAccess.Read,FileShare.Read,1048576)){
     for(;;){
      long op=reader.ReadInt32();
      if(op==0)break;
      if(op==Int32.MinValue){
       Need(c.Name=="data00200.hfa","繁中剧本位置异常。");
       LocalResources.TagTraditional(Target(c),reader,output,c.Size-output.Position);
       continue;
      }
      Need(Math.Abs(op)<=c.Size-output.Position,"差分数据长度异常。");
      if(op>0)CopyBytes(s,output,op);
      else {
       long at=reader.ReadInt64();
       Need(at>=0&&at<=orig.Length+op,"原包与差分信息不匹配。");
       orig.Position=at; CopyBytes(orig,output,-op);
      }
     }
    }
   }
   Need(output.Position==c.Size&&s.ReadByte()==-1,"补丁数据长度校验失败。");
   output.Flush(true);
  }
  Need(Sha(Work(c))==c.After,c.Name+" 生成结果校验失败。");
 }
 void ClearKnown(List<Component> parts) {
  foreach(var c in parts){
   if(NormalFile(Work(c))){
    // A file left after a power loss may have been replaced independently.
    // Preserve unrecognised data, even within our own backup directory.
    if(ownedStage.Contains(Work(c))||Sha(Work(c))==c.After)File.Delete(Work(c));
   }
   if(NormalFile(Removed(c))){
    Need(Sha(Removed(c))==c.After,"无法确认还原暂存文件的来源，已保留。");
    File.Delete(Removed(c));
   }
   if(c.Archive&&NormalFile(Original(c))){
    Need(Sha(Original(c))==c.Before&&Digest(Target(c))==c.Before,"尚未确认原包恢复，已保留备份。");
    File.Delete(Original(c));
   }
  }
  if(NormalFile(record)){ReadRecord();File.Delete(record);}
  if(!Directory.EnumerateFileSystemEntries(store).Any())Directory.Delete(store);
 }
 void Restore(List<Component> parts,bool rollback) {
  if(!rollback)Closed();
  CheckBackup(parts,false);
  if(!rollback)Closed();
  // Each transition is reversible from the journal. A missing game archive can
  // be recovered from a verified original even after an interrupted restore.
  foreach(var c in parts.AsEnumerable().Reverse()){
   status(48+(parts.Count-1-parts.IndexOf(c))*7,"正在还原　"+c.Name);
   string path=Target(c),now=Digest(path);
   if(c.Archive){
    if(now==c.Before)continue;
    Need(Digest(Original(c))==c.Before,"原版备份已改变，已中止还原。");
    if(now=="")File.Move(Original(c),path);
    else{
     Need(now==c.After&&!NormalFile(Removed(c)),"当前资源已改变，未覆盖。");
     File.Replace(Original(c),path,Removed(c),false);
    }
   }else if(now!=""){
    Need(now==c.After&&!NormalFile(Removed(c)),"当前组件已改变，未覆盖。");
    File.Move(path,Removed(c));
   }
  }
  status(89,"正在确认原包完整性");
  foreach(var c in parts)Need(Digest(Target(c))==c.Before,"还原结果异常，已保留备份目录。");
  ClearKnown(parts);
 }
 [System.Runtime.InteropServices.DllImport("kernel32.dll",EntryPoint="GetDiskFreeSpaceExW",CharSet=System.Runtime.InteropServices.CharSet.Unicode,ExactSpelling=true,SetLastError=true)]
 static extern bool GetDiskFreeSpaceEx(string directory,out ulong available,out ulong capacity,out ulong free);
 void Install(List<Component> parts,bool chapters){
  // Ask the target directory so restricted accounts, quotas and volume mount points
  // are checked on the same path as the staging and backup files.
  ulong available,capacity,free;
  Need(GetDiskFreeSpaceEx(Dir,out available,out capacity,out free),"无法查询游戏目录的可用空间。请检查磁盘和目录权限。");
  Need(available>=(ulong)parts.Sum(c=>c.Size)+67108864UL,"磁盘空间不足。含章节标题建议预留 2.5 GB，取消标题图后建议预留 850 MB。");
  Closed();
  Need(!Exists(store),"备份目录已存在，已停止安装。");
  Directory.CreateDirectory(store);
  using(var f=new FileStream(record,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
   knownJournal=ID(chapters);
   byte[] bytes=Encoding.ASCII.GetBytes(knownJournal);f.Write(bytes,0,bytes.Length);f.Flush(true);
  }
  try{
   using(Stream resources=Assembly.GetExecutingAssembly().GetManifestResourceStream("Yozora.payload"))
   using(var zip=new ZipArchive(resources,ZipArchiveMode.Read)){
    foreach(var c in parts){
     int progress=c.Name=="Yozora.bin"?43:c.Name=="Yozora-TC.bin"?53:c.Name=="d3d9.dll"?65:24+parts.IndexOf(c)*8;
     status(progress,"正在生成并校验　"+c.Name);
     Stage(zip,c);
    }
   }
   Closed();
   foreach(var c in parts){
    status(72+parts.IndexOf(c)*4,"正在安装　"+c.Name);
    Need(Digest(Target(c))==c.Before,"安装时文件发生变化，已停止替换。\n"+c.Name);
    if(c.Archive){
     Need(!Exists(Original(c)),"同名备份已存在。");
     File.Replace(Work(c),Target(c),Original(c),false);
    }else File.Move(Work(c),Target(c));
    ownedStage.Remove(Work(c));
   }
   status(94,"正在确认安装结果与备份");
   foreach(var c in parts){
    Need(Digest(Target(c))==c.After,"安装后校验失败。");
    if(c.Archive)Need(Digest(Original(c))==c.Before,"原包备份校验失败。");
   }
  }catch(Exception ex){
   try{Restore(parts,true);}
   catch(Exception why){throw new IOException("安装未完成，保留了原包和记录。请关闭游戏，再用本程序还原。\n"+ex.Message+"\n"+why.Message);}
   throw new IOException("安装未完成，已还原原版文件。\n"+ex.Message);
  }
 }
 internal string Run(string verb,bool chapters){
  using(var guard=new Mutex(false,@"Local\Yozora_WoH_27223256_v1")) {
   bool locked=false;
   try{
    try{locked=guard.WaitOne(0);}catch(AbandonedMutexException){locked=true;}
    Need(locked,"另一个补丁程序正在工作。");
    Basics(verb!="verify");
    if(verb=="restore"){
     Restore(ReadRecord(),false);
     if(Directory.Exists(store))return "原包已还原。备份目录中另有无法确认的文件，已保留。";
     return "原版资源已还原。游戏存档与个人显示设置已保留。";
    }
    if(Installed){
     Need(verb=="verify","已经安装或保留了备份。请先检查或还原原版。");
     CheckBackup(ReadRecord(),true);
     Need(Digest(Path.Combine(Dir,"WoH.exe"))==GameHash,"游戏主程序版本已改变，请先还原补丁。");
     if(previousVersion.Length>0)return "v"+previousVersion+" 校验通过。请先点「还原原版」，再点「安装补丁」升级。";
     return "v1.1.0 标点修订版与原包备份校验通过。";
    }
    var parts=Parts(chapters);
    CheckFresh(parts);
    if(verb=="verify")return "原版文件校验通过，可以安装。";
    Need(verb=="install","未知的操作。");
    Install(parts,chapters);
    return "安装完成。游戏语言请选择「中文（简体）」或「中文（繁體）」。";
   }finally{if(locked)guard.ReleaseMutex();}
  }
 }
}
