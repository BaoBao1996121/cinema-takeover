// Local desktop entry point. No install, associations, network access or elevation.
using System;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.Windows.Forms;
using System.Reflection;
[assembly: AssemblyTitle("入画 · 太空电梯")]
[assembly: AssemblyDescription("本地三维互动放映")]
[assembly: AssemblyProduct("入画")]
[assembly: AssemblyVersion("0.9.0.0")]
class PlayRuhua {
    static string Quote(string s) {
        StringBuilder b=new StringBuilder("\"");
        int n=0;
        foreach (char c in s) {
            if (c=='\\') { ++n; continue; }
            b.Append('\\',c=='"' ? (n*2+1) : n);
            b.Append(c);
            n=0;
        }
        b.Append('\\',n*2);
        b.Append('"');
        return b.ToString();
    }
    [STAThread]
    public static int Main(string[] args) {
        string home=AppDomain.CurrentDomain.BaseDirectory;
        string src=Path.Combine(home,"Engine");
        bool test=Array.IndexOf(args,"--test")>=0;
        string log=Path.Combine(home,"Ruhua.log");
        try {
            string runner=Path.Combine(src,"runtime","python.exe");
            if (!File.Exists(runner)) throw new FileNotFoundException("没有找到运行环境，请保留完整的 Engine 文件夹。");
            ProcessStartInfo info=new ProcessStartInfo();
            info.FileName=runner;
            info.WorkingDirectory=src;
            info.Arguments="-X utf8 -B -u ruhua.py";
            foreach (string arg in args) info.Arguments+=" "+Quote(arg);
            info.UseShellExecute=false;
            info.CreateNoWindow=true;
            info.RedirectStandardError=true;
            info.StandardErrorEncoding=Encoding.UTF8;
            info.RedirectStandardOutput=true;
            info.StandardOutputEncoding=Encoding.UTF8;
            info.EnvironmentVariables["OPENBLAS_NUM_THREADS"]="1";
            info.EnvironmentVariables["RUHUA_PHOTOS"]=Path.Combine(home,"Photos");
            StringBuilder trace=new StringBuilder();
            DataReceivedEventHandler append=delegate(object sender,DataReceivedEventArgs e){
                if(e.Data!=null)lock(trace)trace.AppendLine(e.Data);
            };
            using (Process p=new Process()) {
                p.StartInfo=info;
                p.OutputDataReceived+=append;
                p.ErrorDataReceived+=append;
                p.Start();
                p.BeginOutputReadLine();
                p.BeginErrorReadLine();
                p.WaitForExit();
                if(p.ExitCode!=0 || test) {
                    try { File.WriteAllText(log,trace.ToString(),Encoding.UTF8); } catch (IOException) {}
                    if(p.ExitCode!=0 && !test)
                        MessageBox.Show("放映中断，请检查显卡驱动或文件完整性。详情见同目录的 Ruhua.log。","入画",MessageBoxButtons.OK,MessageBoxIcon.Warning);
                }
                return p.ExitCode;
            }
        } catch(Exception e) {
            if(test) { try { File.WriteAllText(log,e.ToString()); } catch{} }
            else MessageBox.Show(e.Message,"入画",MessageBoxButtons.OK,MessageBoxIcon.Warning);
            return 1;
        }
    }
}
