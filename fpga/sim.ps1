param([string]$Part="xc7a100tcsg324-1", [string[]]$Stages=@("rtl","synth","route"))
$ErrorActionPreference="Stop"
foreach ($stage in $Stages) {
  $files = if ($stage -eq "rtl") {
    (Get-Content sim/files.f | Where-Object {$_ -like "rtl/*"}) + "fpga/artix_top.sv"
  } else { "build/$Part/$stage.v" }
  xvlog.bat -sv $files "$((Get-Command xvlog.bat).Source | Split-Path)/../data/verilog/src/glbl.v" fpga/boot_tb.sv
  if ($LASTEXITCODE) {throw "compile failed"}
  xelab.bat boot_tb glbl -L unisims_ver -L unimacro_ver -L secureip -s check_$stage
  if ($LASTEXITCODE) {throw "elaboration failed"}
  $result = xsim.bat check_$stage -runall
  $result | Set-Content "build/$Part/$stage-sim.txt"
  if ($LASTEXITCODE -or !($result -match "PASS boot")) {throw "check $stage simulation log"}
  $result | Select-String "PASS boot"
}
