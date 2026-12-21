set d build/xc7a100tcsg324-1
open_checkpoint $d/route.dcp
write_verilog -force -mode timesim -sdf_anno true -sdf_file build/xc7a100tcsg324-1/timing.sdf $d/timing.v
write_sdf -force -process_corner slow $d/timing.sdf
