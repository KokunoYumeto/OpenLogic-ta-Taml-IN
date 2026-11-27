param([string]$Master='tamil-batch001.tex',[int]$Passes=2,[ValidateSet('xelatex','lualatex')][string]$Engine='xelatex',[ValidateSet('batchmode','nonstopmode')][string]$Interaction='batchmode',[ValidateRange(1000,60000)][int]$AcquisitionTimeoutMs=60000,[switch]$BibTeX,[string]$ReceiptName='TEX-B001-RECEIPT',[string]$StateDirectory=$PSScriptRoot)
$ErrorActionPreference='Stop'
$jobMemoryLimitBytes=[uint64]5000000000
$build=$PSScriptRoot
$state=[IO.Path]::GetFullPath($StateDirectory)
if(-not (Test-Path -LiteralPath $state -PathType Container)){throw 'State directory does not exist'}
if ($Master -notmatch '^[a-zA-Z0-9_-]+\.tex$') { throw 'Unsafe master filename' }
if ($Passes -lt 1 -or $Passes -gt 4) { throw 'Invalid pass count' }
if ($ReceiptName -notmatch '^[a-zA-Z0-9_-]+$') { throw 'Unsafe receipt name' }
if ($BibTeX -and $Passes -lt 3) { throw 'Bibliography build requires at least three engine passes' }

function Get-OutputStamp([string]$Name) {
 $item=Get-Item -LiteralPath (Join-Path $build $Name) -ErrorAction SilentlyContinue
 if ($null -ne $item -and -not $item.PSIsContainer) {
  return [ordered]@{name=$Name;bytes=$item.Length;written=$item.LastWriteTimeUtc}
 }
}
function Get-FreshOutput([string]$Name, $Previous, [DateTime]$PassStart) {
 $current=Get-OutputStamp $Name
 if ($null -eq $current -or $current.bytes -eq 0 -or $current.written -lt $PassStart.AddSeconds(-2)) { return }
 if ($null -ne $Previous -and $current.written -eq $Previous.written -and $current.bytes -eq $Previous.bytes) { return }
 $digest=(Get-FileHash -LiteralPath (Join-Path $build $Name) -Algorithm SHA256).Hash.ToLowerInvariant()
 return [ordered]@{name=$Name;bytes=$current.bytes;sha256=$digest}
}

$mutex=New-Object Threading.Mutex($false,'Global\InterlanguageTeXSlotV1')
$owned=$false
$abandoned=$false
$receipt=[ordered]@{schema='openlogic-tamil-tex-guard/1';mutex='Global\InterlanguageTeXSlotV1';acquisition_timeout_ms=$AcquisitionTimeoutMs;job_memory_limit_bytes=$jobMemoryLimitBytes;master=$Master;engine=$Engine;started_utc=[DateTime]::UtcNow.ToString('o');passes=@();status='starting';abandoned_mutex=$false}
try {
 try {$owned=$mutex.WaitOne($AcquisitionTimeoutMs)} catch [Threading.AbandonedMutexException] {$owned=$true;$abandoned=$true}
 if (-not $owned) {$receipt.status='slot-unavailable';throw 'TeX slot unavailable within bounded timeout'}
 $receipt.abandoned_mutex=$abandoned
 Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class TamilTeXJob {
 [StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)] public struct SI { public int cb; public string r;public string desktop;public string title;public int x,y,xs,ys,xc,yc,fill,flags;public short show,cb2;public IntPtr r2,stdin,stdout,stderr; }
 [StructLayout(LayoutKind.Sequential)] public struct PI { public IntPtr process,thread;public int pid,tid; }
 [StructLayout(LayoutKind.Sequential)] public struct ACCT {public long user,kernel,pu,pk;public uint faults,total,active,terminated;}
 [StructLayout(LayoutKind.Sequential)] public struct LIMITS {public long processTime,jobTime;public uint flags;public UIntPtr minimumWorkingSet,maximumWorkingSet;public uint activeProcessLimit;public UIntPtr affinity;public uint priorityClass,schedulingClass;}
 [StructLayout(LayoutKind.Sequential)] public struct IOC {public ulong readOps,writeOps,otherOps,readBytes,writeBytes,otherBytes;}
 [StructLayout(LayoutKind.Sequential)] public struct EXTENDED {public LIMITS basic;public IOC io;public UIntPtr processMemory,jobMemory,peakProcessMemory,peakJobMemory;}
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern bool CreateProcess(string app,System.Text.StringBuilder cmd,IntPtr pa,IntPtr ta,bool inherit,uint flags,IntPtr env,string cwd,ref SI si,out PI pi);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode)] static extern IntPtr CreateJobObject(IntPtr a,string n);
 [DllImport("kernel32.dll")] static extern bool AssignProcessToJobObject(IntPtr j,IntPtr p);
 [DllImport("kernel32.dll",SetLastError=true)] static extern bool SetInformationJobObject(IntPtr j,int c,ref EXTENDED limits,int len);
 [DllImport("kernel32.dll")] static extern uint ResumeThread(IntPtr t);
 [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h,uint ms);
 [DllImport("kernel32.dll")] static extern bool GetExitCodeProcess(IntPtr p,out uint code);
 [DllImport("kernel32.dll")] static extern bool QueryInformationJobObject(IntPtr j,int c,out ACCT a,int len,IntPtr ret);
 [DllImport("kernel32.dll")] static extern bool TerminateJobObject(IntPtr j,uint c);
 [DllImport("kernel32.dll")] static extern bool TerminateProcess(IntPtr p,uint c);
 [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
 public static uint Run(string exe,string args,string cwd,ulong jobMemoryLimitBytes) {
  IntPtr job=CreateJobObject(IntPtr.Zero,null); if(job==IntPtr.Zero)throw new Exception("CreateJobObject failed");
  PI pi=new PI();bool assigned=false;
  try {
   // If the host exits before finally runs, closing its last job handle also
   // requests termination of the captured tree. Kernel cleanup ordering relative
   // to an abandoned mutex is not asserted here.
   const uint JOB_OBJECT_LIMIT_JOB_MEMORY=0x0200;
   const uint JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE=0x2000;
   const int JobObjectExtendedLimitInformation=9;
   EXTENDED limits=new EXTENDED();
   limits.basic.flags=JOB_OBJECT_LIMIT_JOB_MEMORY | JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
   limits.jobMemory=new UIntPtr(jobMemoryLimitBytes);
   if(!SetInformationJobObject(job,JobObjectExtendedLimitInformation,ref limits,Marshal.SizeOf(typeof(EXTENDED))))
    throw new Exception("Job memory limit and kill-on-close setup failed "+Marshal.GetLastWin32Error());
   SI si=new SI();si.cb=Marshal.SizeOf(si);
   if(!CreateProcess(exe,new System.Text.StringBuilder("\""+exe+"\" "+args),IntPtr.Zero,IntPtr.Zero,false,0x08000004,IntPtr.Zero,cwd,ref si,out pi))throw new Exception("CreateProcess failed "+Marshal.GetLastWin32Error());
   if(!AssignProcessToJobObject(job,pi.process)){TerminateProcess(pi.process,1);throw new Exception("Job assignment failed");}
   assigned=true; if(ResumeThread(pi.thread)==0xFFFFFFFF)throw new Exception("Process resume failed");
   var deadline=DateTime.UtcNow.AddMinutes(6);
   while(true){ ACCT a;if(!QueryInformationJobObject(job,1,out a,Marshal.SizeOf(typeof(ACCT)),IntPtr.Zero))throw new Exception("Job query failed");if(a.active==0)break;if(DateTime.UtcNow>deadline)throw new Exception("Captured TeX tree timeout");System.Threading.Thread.Sleep(200); }
   uint result;if(!GetExitCodeProcess(pi.process,out result))throw new Exception("Process exit-code query failed");return result;
  } finally {
   if(assigned) {
    bool terminationRequested=false;
    while(true) {
     ACCT a;
     bool observed=QueryInformationJobObject(job,1,out a,Marshal.SizeOf(typeof(ACCT)),IntPtr.Zero);
     if(observed && a.active==0)break;
     if(!terminationRequested){TerminateJobObject(job,1);terminationRequested=true;}
     // Fail closed: never return to the mutex-release path until all captured processes are gone.
     System.Threading.Thread.Sleep(200);
    }
   } else if(pi.process!=IntPtr.Zero) {
    TerminateProcess(pi.process,1);
    WaitForSingleObject(pi.process,0xFFFFFFFF);
   }
   if(pi.thread!=IntPtr.Zero)CloseHandle(pi.thread);
   if(pi.process!=IntPtr.Zero)CloseHandle(pi.process);
   CloseHandle(job);
  }
 }
}
'@
 $enginePath=(Get-Command $Engine -ErrorAction Stop).Source
 $stem=[IO.Path]::GetFileNameWithoutExtension($Master)
 $outputNames=@(($stem+'.pdf'), ($stem+'.synctex.gz'), ($stem+'.synctex'))
 for($pass=1;$pass -le $Passes;$pass++) {
  if ($pass -eq $Passes) {
   $previousOutputs=@{}
   foreach ($name in $outputNames) { $previousOutputs[$name]=Get-OutputStamp $name }
   $finalPassStart=[DateTime]::UtcNow
  }
  $code=[TamilTeXJob]::Run($enginePath,('-recorder -no-shell-escape -synctex=1 -interaction='+$Interaction+' -halt-on-error "'+$Master+'"'),$build,$jobMemoryLimitBytes)
  $log=Join-Path $build ([IO.Path]::GetFileNameWithoutExtension($Master)+'.log')
  $content=if(Test-Path -LiteralPath $log){Get-Content -Raw -LiteralPath $log}else{''}
  $issues=@($content -split "`n" | Where-Object {$_ -match '^!|Missing character:|Overfull|undefined references|LaTeX Warning'})
  $receipt.passes+=@{pass=$pass;exit_code=$code;issues=$issues}
  if($code -ne 0){$receipt.status='engine-failed';throw ('TeX engine failed with exit code '+$code)}
  if($BibTeX -and $pass -eq 1) {
   $bibPath=(Get-Command bibtex -ErrorAction Stop).Source
   $bibCode=[TamilTeXJob]::Run($bibPath,('"'+$stem+'"'),$build,$jobMemoryLimitBytes)
   $bibLog=Join-Path $build ($stem+'.blg')
   $bibContent=if(Test-Path -LiteralPath $bibLog){Get-Content -Raw -LiteralPath $bibLog}else{''}
   $bibIssues=@($bibContent -split "\n" | Where-Object {$_ -match 'Warning--|error message|couldn.t open|not found|Illegal'})
   $receipt.bibliography=@{engine='bibtex';exit_code=$bibCode;issues=$bibIssues}
   if($bibCode -ne 0){$receipt.status='bibliography-failed';throw ('BibTeX failed with exit code '+$bibCode)}
  }
 }
 $finalOutputs=@(foreach ($name in $outputNames) { Get-FreshOutput $name $previousOutputs[$name] $finalPassStart })
 $receipt.final_pass_outputs=$finalOutputs
 $receipt.status='built'
} catch { $receipt.error=$_.Exception.Message }
finally {
 if($owned){
  try { foreach($extension in @('log','fls','aux','out','blg','bbl')) {
   $f=Join-Path $build ([IO.Path]::GetFileNameWithoutExtension($Master)+'.'+$extension)
   if(Test-Path -LiteralPath $f){$s=Get-Content -Raw -LiteralPath $f;if($null -eq $s){$s=''};$s=$s.Replace($env:USERPROFILE,'<USERPROFILE>').Replace($env:USERPROFILE.Replace('\','/'),'<USERPROFILE>');[IO.File]::WriteAllText($f,$s,[Text.UTF8Encoding]::new($false))}
  }} finally {$mutex.ReleaseMutex()}
 }
 $mutex.Dispose()
 $receipt.finished_utc=[DateTime]::UtcNow.ToString('o')
 $json=($receipt|ConvertTo-Json -Depth 6).Replace($env:USERPROFILE,'<USERPROFILE>').Replace($env:USERPROFILE.Replace('\','/'),'<USERPROFILE>')
 $receiptPath=Join-Path $state ($ReceiptName+'.json')
 if(Test-Path -LiteralPath $receiptPath){Copy-Item -LiteralPath $receiptPath -Destination (Join-Path $state ($ReceiptName+'-'+[DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')+'.json'))}
 $json|Set-Content -LiteralPath $receiptPath -Encoding utf8
 Write-Output $json
}
