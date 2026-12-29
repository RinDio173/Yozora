using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Threading.Tasks;

// Restore the exact memory-mapped layout cache from two verified local resources.
// Dot products are integer-only so CPU, DPI, language and installed fonts cannot
// affect the result. The complete staged file is checked before any replacement.
internal sealed class OfflineCache {
    sealed class Tap {
        internal int First;
        internal int[] Weight;
    }
    struct Tile {
        internal int Source,X,Y,W,H,Dx,Dy,CropW,CropH,Offset,Literal;
        internal int Bytes {get{return 2*CropW*CropH;}}
    }
    static void Check(bool ok){
        if(!ok)throw new InvalidDataException("离线排版数据不完整，请重新获取安装器。");
    }
    static int U16(byte[] b,int p){return b[p]|b[p+1]<<8;}
    static int I32(byte[] b,int p){return U16(b,p)|U16(b,p+2)<<16;}
    static void Put16(byte[] b,int p,int x){b[p]=(byte)x;b[p+1]=(byte)(x>>8);}
    static void Put32(byte[] b,int p,int x){Put16(b,p,x);Put16(b,p+2,x>>16);}
    static byte[] Exact(BinaryReader r,int n) {
        var b=r.ReadBytes(n);Check(b.Length==n);return b;
    }
    static byte[] Columns(BinaryReader r,int count,int width) {
        byte[] all=new byte[checked(count*width)],col=new byte[count];
        for(int x=0;x<width;x++){
            int filled=0;
            while(filled<count){
                int n=r.Read(col,filled,count-filled);
                Check(n>0);filled+=n;
            }
            for(int i=0,j=x;i<count;i++,j+=width)all[j]=col[i];
        }
        return all;
    }
    readonly BinaryReader r;
    readonly BinaryWriter output;
    readonly Action<int> report;
    readonly Tap[][] taps=new Tap[74][];
    readonly Dictionary<int,int> indices=new Dictionary<int,int>();
    byte[][] atlas;
    Tile[] tiles;
    byte[] literals;
    int rows,items,hits,nTiles,pixelSize,tailSize,litSize;
    OfflineCache(Stream input,Stream file,Action<int> progress){
        r=new BinaryReader(input,Encoding.ASCII,true);
        output=new BinaryWriter(file,Encoding.ASCII,true);
        report=progress;
    }
    internal static void Restore(Stream input,Stream file,long total,string font,string script,bool tc,Action<int> progress) {
        var cache=new OfflineCache(input,file,progress);
        cache.Header(total,font);
        cache.Records(script,tc);
        cache.Textures();
        cache.output.Write(Exact(cache.r,cache.tailSize));
        cache.output.Flush();
    }
    void Header(long total,string font) {
        Check(r.ReadUInt32()==0x31464f59);
        byte[] h=Exact(r,56);
        Check(Encoding.ASCII.GetString(h,0,8)=="YOZORA05"&&I32(h,8)==total);
        rows=I32(h,12);items=I32(h,16);hits=I32(h,20);nTiles=I32(h,24);
        pixelSize=I32(h,28);tailSize=I32(h,32);
        Check(rows==96536&&items>0&&items<=6500000&&hits>=0&&hits<500000&&nTiles>0&&nTiles<=120000);
        Check(pixelSize>0&&tailSize>0&&tailSize<5000000);
        Check(56L+rows*28L+items*12L+hits*12L+nTiles*8L+pixelSize+tailSize==total);
        output.Write(h);
        int count=r.ReadByte();
        var names=new string[count];
        for(int i=0;i<count;i++){
            int len=r.ReadByte(); Check(len>0&&len<=96);
            names[i]=Encoding.ASCII.GetString(Exact(r,len));
        }
        report(0);
        var fonts=LocalResources.Read(font,names,true);
        atlas=new byte[count+1][];
        for(int i=0;i<count;i++)atlas[i+1]=fonts[names[i]];
        int sizes=r.ReadByte();Check(sizes>0&&sizes<=73);
        for(int i=0;i<sizes;i++){
            int width=r.ReadByte();Check(width>0&&width<=73&&taps[width]==null);
            taps[width]=new Tap[width];
            for(int j=0;j<width;j++){
                int start=r.ReadByte(),n=r.ReadByte();
                Check(n>0&&start+n<=73);
                var tap=new Tap{First=start,Weight=new int[n]};
                long bound=1<<21;
                for(int k=0;k<n;k++){tap.Weight[k]=r.ReadInt32();bound+=Math.Abs(255L*tap.Weight[k]);}
                Check(bound<Int32.MaxValue);
                taps[width][j]=tap;
            }
        }
        byte[] tab=Columns(r,nTiles,12);
        tiles=new Tile[nTiles];
        int offset=0;
        for(int j=0;j<nTiles;j++){
            int p=j*12;
            int cell=tab[p+1];
            Tile t=new Tile{
                Source=tab[p],X=cell%14*73,Y=cell/14*73,W=tab[p+2],H=tab[p+3],
                Dx=tab[p+4],Dy=tab[p+5],CropW=tab[p+6],CropH=tab[p+7],Offset=offset,Literal=litSize
            };
            Check(t.Source<=count&&cell<98&&t.W<=73&&t.H<=73&&taps[t.W]!=null&&taps[t.H]!=null);
            Check(t.CropW>0&&t.CropH>0&&t.CropW+t.Dx<=t.W&&t.CropH+t.Dy<=t.H);
            offset=checked(offset+t.Bytes);Check(offset<=pixelSize);
            if(t.Source==0)litSize+=t.Bytes;
            tiles[j]=t;
            indices.Add(I32(tab,p+8),j);
        }
        Check(pixelSize-offset<4&&litSize<=16000000);
    }
    void Records(string script,bool tc) {
        report(1);
        var names=new[]{"script_text_ja.ctd",tc?"script_text_zt.ctd":"script_text_zc.ctd"};
        var data=LocalResources.Read(script,names,false);
        var lines=new string[2][];
        for(int j=0;j<2;j++){
            lines[j]=new UTF8Encoding(false,true).GetString(data[names[j]]).Split('\n');
            Check(lines[j].Length==rows/4+1);
        }
        var row=Columns(r,rows,28);
        var itemsData=Columns(r,items,12);
        int[] cursor=new int[2];
        for(int i=0;i<rows;i++){
            int first=I32(row,i*28),n=I32(row,i*28+4);
            Check(first>=0&&n>=0&&n<=items-first);
            cursor[0]=cursor[1]=0;
            for(int j=first;j<first+n;j++){
                int k=j*12,packed=I32(itemsData,k+4);
                if(packed>=0)continue;
                int style=itemsData[k+8];
                Check(style==0||style==3);
                int lang=style/3;
                int delta=(packed>>24)&127; if(delta>=64)delta-=128;
                int lineIndex=i%(rows/4)+delta;
                Check(lineIndex>=0&&lineIndex<rows/4);
                string line=lines[lang][lineIndex];
                int at=(delta==0?cursor[lang]:0)+((packed>>16)&255);
                Check(at<line.Length);
                if(delta==0)cursor[lang]=at+1;
                int key=((packed&65535)<<16)|line[at],id;
                Check(indices.TryGetValue(key,out id));
                Put32(itemsData,k+4,id);
            }
        }
        int x=0,y=0;
        for(int i=0;i<itemsData.Length;i+=12){
            int id=I32(itemsData,i+4);Check(id>=0&&id<tiles.Length);
            x=(x+U16(itemsData,i))&65535;y=(y+U16(itemsData,i+2))&65535;
            Put16(itemsData,i,x+tiles[id].Dx);Put16(itemsData,i+2,y+tiles[id].Dy);
        }
        output.Write(row);
        output.Write(itemsData);
        output.Write(Columns(r,hits,12));
        foreach(Tile t in tiles){
            output.Write(t.Offset);
            output.Write((ushort)t.CropW);
            output.Write((ushort)t.CropH);
        }
        Check(r.ReadInt32()==litSize);
        literals=Exact(r,litSize);
    }
    static byte Clip(int v){return (byte)(v<0?0:v>255?255:v);}
    // Horizontal pass also retains the fringe before the second filter.
    void Sample(Tile t,byte[] target,int dest,byte[] tmp) {
        if(t.Source==0){Buffer.BlockCopy(literals,t.Literal,target,dest,t.Bytes);return;}
        byte[] sheet=atlas[t.Source];
        Tap[] hs=taps[t.W],vs=taps[t.H];
        for(int layer=0;layer<2;layer++){
            int source=(t.Y+511*layer)*1024+t.X;
            for(int x=0;x<t.CropW;x++){
                Tap a=hs[x+t.Dx];
                int[] w=a.Weight;
                int start=source+a.First;
                for(int y=0;y<73;y++,start+=1024){
                    int sum=1<<21;
                    for(int k=0;k<w.Length;k++)sum+=sheet[start+k]*w[k];
                    tmp[x*73+y]=Clip(sum>>22);
                }
            }
            int offset=dest+layer;
            for(int y=0;y<t.CropH;y++){
                Tap b=vs[y+t.Dy];
                int[] w=b.Weight;
                int start=b.First;
                for(int x=0;x<t.CropW;x++,start+=73){
                    int sum=1<<21;
                    for(int k=0;k<w.Length;k++)sum+=tmp[start+k]*w[k];
                    int v=sum>>22;
                    target[offset]=(byte)(v<3?0:v>255?255:v);offset+=2;
                }
            }
        }
    }
    void Textures(){
        var options=new ParallelOptions{MaxDegreeOfParallelism=Math.Max(1,Math.Min(8,Environment.ProcessorCount-1))};
        byte[] batch=new byte[8*1024*1024];
        int last=-1;
        for(int i=0;i<nTiles;){
            int p=tiles[i].Offset,end=i;
            while(end<nTiles&&tiles[end].Offset-p+tiles[end].Bytes<=batch.Length)end++;
            Check(end>i);
            int size=tiles[end-1].Offset-p+tiles[end-1].Bytes;
            Parallel.For<byte[]>(i,end,options,()=>new byte[73*73],(j,loop,scratch)=>{
                Tile t=tiles[j];
                Sample(t,batch,t.Offset-p,scratch);return scratch;
            },scratch=>{});
            output.Write(batch,0,size);
            int progress=2+((end*6)/nTiles);
            if(progress!=last){report(progress);last=progress;}
            i=end;
        }
        Tile tail=tiles[tiles.Length-1];
        output.Write(new byte[pixelSize-tail.Offset-tail.Bytes]);
    }
}