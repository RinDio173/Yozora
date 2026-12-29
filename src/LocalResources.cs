using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

// Decoder restricted to the verified archives of the supported Steam build.
// No files are unpacked to the working directory.
internal static class LocalResources {
    static void Check(bool v) {
        if(!v)throw new InvalidDataException("本地字库或文本结构异常，请核对游戏版本。");
    }
    internal static Dictionary<string,byte[]> Read(string path, string[] names, bool font) {
        var need=new HashSet<string>(names,StringComparer.Ordinal);
        var result=new Dictionary<string,byte[]>(StringComparer.Ordinal);
        using(var file=File.OpenRead(path))
        using(var br=new BinaryReader(file)) {
            Check(Encoding.ASCII.GetString(br.ReadBytes(12))=="HUNEXGGEFA10");
            int n=br.ReadInt32();
            Check(n>0&&n<=4096);
            long start=16L+n*128;
            for(int i=0;i<n&&need.Count>0;i++) {
                file.Position=16L+128*i;
                string key=Encoding.ASCII.GetString(br.ReadBytes(96)).TrimEnd('\0');
                if(!need.Remove(key))continue;
                long at=br.ReadUInt32()+start;
                int count=br.ReadInt32();
                Check(count>0&&count<=4*1024*1024&&at<=file.Length-count);
                file.Position=at;
                byte[] bytes=br.ReadBytes(count);
                Check(bytes.Length==count);
                result.Add(key,font?Font(bytes):Script(bytes));
            }
        }
        Check(need.Count==0);
        return result;
    }
    // MZX0 pages use a 64-word literal ring. Repetitions are resolved before
    // converting the original [204,255] alpha scale to 8-bit coverage.
    static byte[] Font(byte[] v) {
        int p=0;
        while(p<=v.Length-8&&BitConverter.ToUInt32(v,p)!=0x30585a4d)p++;
        Check(p<=v.Length-8&&BitConverter.ToUInt32(v,p+4)==1048576); p+=8;
        var a=new byte[1048576]; var ring=new byte[128];
        int outPos=0,idx=0,left=0;
        while(outPos<a.Length) {
            if(left<=0)left=4096;
            Check(p<v.Length);
            int op=v[p++],count=(op>>2)+1,kind=op&3;
            if(kind==2) {
                a[outPos++]=ring[2*count-2];a[outPos++]=ring[2*count-1];
                left--;continue;
            }
            int len=count*2;
            Check(len<=a.Length-outPos);
            if(kind==3) {
                Check(p<=v.Length-len);
                Buffer.BlockCopy(v,p,a,outPos,len);
                for(int j=0;j<len;j++)ring[(idx+j)&127]=v[p+j];
                idx=(idx+len)&127;p+=len;outPos+=len;
            } else if(kind==0&&left==4096) {
                outPos+=len;
            } else {
                Check(kind==0||p<v.Length);
                int d=kind==0?2:2*(v[p++]+1);
                Check(outPos>=d);
                for(int j=0;j<len;j++){a[outPos]=a[outPos-d];outPos++;}
            }
            left-=count;
        }
        for(int j=0;j<a.Length;j++) {
            if(a[j]<204)Check(false);
            a[j]=(byte)((a[j]-204)*5);
        }
        return a;
    }
    sealed class Bits {
        readonly byte[] data;
        int at;
        internal Bits(byte[] v,int start){data=v;at=start*8;}
        internal int Take(int n){
            Check(at+n<=data.Length*8);int val=0;
            for(int j=0;j<n;j++,at++)val=(val<<1)|((data[at>>3]>>(7-(at&7)))&1);
            return val;
        }
        internal int Symbol(int[] lo,int[] hi,int root){
            int k=root;
            while(k>=128)k=(Take(1)==0?lo:hi)[k];
            return k;
        }
    }
    // The installer contains a byte per cue, never a copy of the ZT story.
    // Repack the local text verbatim apart from the three marker cells.
    internal static void TagTraditional(string path,BinaryReader flags,Stream file,long available) {
        const string name="script_text_zt.ctd";
        var enc=new UTF8Encoding(false,true);
        var data=Read(path,new[]{name},false)[name];
        string[] lines=enc.GetString(data).Split('\n');
        Check(lines.Length==24135&&lines[24134]=="");
        var text=new StringBuilder(data.Length);
        for(int i=0;i<24134;i++){
            byte flag=flags.ReadByte();
            Check(flag<=2&&lines[i].EndsWith("\r",StringComparison.Ordinal));
            if(flag==2)text.Append("@r");
            if(flag!=0&&i>=19667&&i<=20466){
                int k=i-19667;
                text.Append((char)(0x3420+k/100)).Append((char)(0x3420+k/10%10)).Append((char)(0x3420+k%10));
            }
            else if(flag!=0)text.Append((char)(0x3420+(i>>10))).Append((char)(0x3400+((i>>5)&31))).Append((char)(0x3420+(i&31)));
            text.Append(lines[i]).Append('\n');
        }
        byte[] raw=enc.GetBytes(text.ToString());
        Check(567L+raw.Length+(raw.Length+127)/128<=available);
        ulong sum=0;
        uint[] weights={233,277,311,433};
        for(int i=0;i<raw.Length;i++)sum=unchecked((sum+raw[i])*weights[i&3]);
        using(var w=new BinaryWriter(file,Encoding.ASCII,true)){
            w.Write(Encoding.ASCII.GetBytes("LenZuCompressor\0"));
            w.Write(49);w.Write(48);w.Write(0L);
            w.Write(raw.Length);w.Write((uint)(sum>>32));w.Write((uint)sum);w.Write(raw.Length);
            w.Write(new byte[]{6,7,7,14,7,2,128});
            for(int i=0;i<128;i++)w.Write(1);
            for(int i=0;i<raw.Length;i+=128){
                int n=Math.Min(raw.Length-i,128);
                w.Write((byte)(128-n));w.Write(raw,i,n);
            }
        }
    }
    // Both script tables in the staged archive use a 7-bit full weight table.
    static byte[] Script(byte[] raw) {
        Check(raw.Length>567&&Encoding.ASCII.GetString(raw,0,16)=="LenZuCompressor\0");
        int n=BitConverter.ToInt32(raw,32);
        Check(n>0&&n<4*1024*1024);
        Check(raw[49]==7&&raw[50]==7&&raw[51]==14&&raw[52]==7&&raw[53]==2&&raw[54]==128);
        int[] lo=new int[255],hi=new int[255];
        var weights=new long[255];
        for(int j=0;j<128;j++)weights[j]=BitConverter.ToUInt32(raw,55+4*j);
        int nodes=128,root=0;
        for(;;){
            int first=-1,second=-1;
            for(int i=0;i<nodes;i++) {
                if(weights[i]==0)continue;
                if(first<0||weights[i]<weights[first]){second=first;first=i;}
                else if(second<0||weights[i]<weights[second])second=i;
            }
            Check(first>=0);
            if(second<0){root=first;break;}
            Check(nodes<255);
            lo[nodes]=second;hi[nodes]=first;
            weights[nodes++]=weights[first]+weights[second];
            weights[first]=weights[second]=0;
        }
        var bits=new Bits(raw,567);var plain=new byte[n];
        int p=0;
        while(p<n){
            bool back=bits.Take(1)!=0;
            int length=bits.Symbol(lo,hi,root);
            if(!back) {
                for(int i=0;i<=length&&p<n;i++)plain[p++]=(byte)bits.Take(8);
            }else{
                int d=(bits.Symbol(lo,hi,root)<<7)+bits.Take(7)+2;
                Check(d<=p);
                for(int i=0;i<length+2&&p<n;i++){plain[p]=plain[p-d];p++;}
            }
        }
        return plain;
    }
}