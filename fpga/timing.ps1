param([ValidateSet("inertial","transport","explicit")][string]$Mode="explicit")
$ErrorActionPreference="Stop"
$d="build/xc7a100tcsg324-1"
vivado.bat -mode batch -nojournal -nolog -source fpga/timing.tcl
if ($LASTEXITCODE) {throw "export"}
xvlog.bat "$d/timing.v" "$((Get-Command xvlog.bat).Source | Split-Path)/../data/verilog/src/glbl.v"
if ($LASTEXITCODE) {throw "netlist"}
xvlog.bat -sv fpga/boot_tb.sv
if ($LASTEXITCODE) {throw "testbench"}
$options = @()
if ($Mode -eq "inertial") {
    $options = @("-debug","typical")
} else {
    $options = @("-transport_int_delays","-pulse_r","0","-pulse_int_r","0")
    if ($Mode -eq "explicit") { $options += @("-pulse_e","0","-pulse_int_e","0") }
}
xelab.bat boot_tb glbl -L simprims_ver -L secureip -s timed_$Mode @options
if ($LASTEXITCODE) {throw "elaborate"}
xsim.bat timed_$Mode -runall | Tee-Object "$d/$Mode.txt"
if ($LASTEXITCODE -or !(Select-String -Quiet -Path "$d/$Mode.txt" -Pattern "PASS boot")) {throw "timing simulation"}
