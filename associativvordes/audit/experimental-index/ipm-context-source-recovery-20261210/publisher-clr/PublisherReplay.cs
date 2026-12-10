// Reproduce the original FrequencyWords publisher's XmlReader loop exactly.
// Source: hermitdave/FrequencyWords, 525f9b560de45753a5ea01069454e72e9aa541c6,
// src/FrequencyListBuilder/Program.cs, ProcessSubtitleGZ.
// All frequency observations are confined to the locked published vocabulary.
// Modern .NET runtime is recorded, not assumed to be the original CLR.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using System.Xml;

class PublisherReplay {
    static IEnumerable<string> Tokens(Stream stream) {
        using (var fileReader = XmlReader.Create(stream)) {
            while (!fileReader.EOF) {
                fileReader.Read();
                if (fileReader.Name.Equals("w")) {
                    yield return fileReader.ReadInnerXml().ToLowerInvariant();
                }
            }
        }
    }
    static void Check(bool cond, string msg) { if (!cond) throw new Exception(msg); }
    static void SelfTest() {
        string sample = "<doc><w>AbC</w>\n<w>DEF</w>\n<w>A&amp;B</w></doc>";
        using var s = new MemoryStream(System.Text.Encoding.UTF8.GetBytes(sample));
        var v = Tokens(s).ToArray();
        Check(v.Length == 3 && v[0] == "abc" && v[1] == "def" && v[2] == "a&amp;b", "ReadInnerXml fixture");
        Console.WriteLine("Publisher XML reader fixture passed");
    }
    static int Main(string[] args) {
        if(args.Length == 1 && args[0]=="--self-test") { SelfTest(); return 0; }
        Check(args.Length==5,"zip plan.txt wanted.txt result.tsv workers");
        var plan=File.ReadAllLines(args[1]);
        var wanted=File.ReadAllLines(args[2]).ToHashSet(StringComparer.Ordinal);
        Check(plan.Length==plan.Distinct(StringComparer.Ordinal).Count() && wanted.Count>0,"unique document plan");
        int workers=int.Parse(args[4], CultureInfo.InvariantCulture), next=-1;
        Check(workers>=1 && workers<=16,"workers");
        var counts = Enumerable.Range(0,workers).Select(_=>new Dictionary<string,long>(StringComparer.Ordinal)).ToArray();
        var failed = Enumerable.Range(0,workers).Select(_=>new List<string>()).ToArray();
        var totals=new long[workers]; int completed=0;
        Parallel.For(0, workers, new ParallelOptions {MaxDegreeOfParallelism=workers}, k=>{
            using var z=ZipFile.OpenRead(args[0]);
            for(;;) {
                int i=Interlocked.Increment(ref next);
                if(i>=plan.Length) break;
                var entry=z.GetEntry(plan[i]) ?? throw new Exception("Missing selected entry "+plan[i]);
                // A CRC/read error is a transport failure, not a publisher XML exception.
                using var buf=new MemoryStream();
                using(var stream=entry.Open()) stream.CopyTo(buf);
                Check(buf.Length==entry.Length,"entry size");
                buf.Position=0;
                try {
                    foreach(var w in Tokens(buf)) {
                        totals[k]++;
                        if(wanted.Contains(w)) counts[k][w]=counts[k].GetValueOrDefault(w)+1;
                    }
                } catch(XmlException) {
                    // Same behavior as publisher: retain counts before malformed XML.
                    failed[k].Add(plan[i]);
                }
                int done=Interlocked.Increment(ref completed);
                if(done%10000==0) Console.WriteLine("PUBLISHER_XML_DOCS "+done+"/"+plan.Length);
            }
        });
        Check(completed==plan.Length,"complete document census");
        var sum=new Dictionary<string,long>(StringComparer.Ordinal);
        foreach(var c in counts) foreach(var kv in c) sum[kv.Key]=sum.GetValueOrDefault(kv.Key)+kv.Value;
        using(var f=new StreamWriter(args[3],false,new System.Text.UTF8Encoding(false))) {
            foreach(var kv in sum.OrderBy(x=>x.Key,StringComparer.Ordinal)) f.WriteLine(kv.Key+"\t"+kv.Value.ToString(CultureInfo.InvariantCulture));
        }
        File.WriteAllLines(args[3]+".malformed", failed.SelectMany(x=>x).OrderBy(x=>x,StringComparer.Ordinal));
        File.WriteAllText(args[3]+".meta",completed+"\t"+totals.Sum()+"\t"+System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription+"\n");
        Console.WriteLine("PUBLISHER_XML_DONE "+completed+" "+totals.Sum());
        return 0;
    }
}
