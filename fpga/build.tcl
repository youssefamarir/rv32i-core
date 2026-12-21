set part [lindex $argv 0]
if {$part eq ""} {set part xc7a100tcsg324-1}
set dir build/$part
file mkdir $dir
set fp [open sim/files.f]
foreach src [split [read $fp] "\n"] {
  if {[string match rtl/* $src]} {read_verilog -sv $src}
}
close $fp
read_verilog -sv fpga/artix_top.sv
read_xdc fpga/core.xdc
synth_design -top artix_top -part $part -mode out_of_context
proc reports {step} {
  global dir
  report_utilization -file $dir/$step-util.rpt
  report_timing_summary -report_unconstrained -file $dir/$step-timing.rpt
  write_verilog -force -mode funcsim $dir/$step.v
  write_checkpoint -force $dir/$step.dcp
}
reports synth
opt_design
place_design
phys_opt_design
route_design
reports route
report_route_status -file $dir/status.rpt
report_drc -file $dir/drc.rpt
