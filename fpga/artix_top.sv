`timescale 1ns/1ps
module artix_top(input logic clk, rst, output logic [31:0] signature,
                 output logic done, written);
  rv_top #(.PIPELINE(1), .ROM_FILE("build/tests/demo/demo.hex")) cpu (
    .clk(clk), .rst(rst), .halted(done), .sig_value(signature),
    .sig_written(written), .tr_mask(2'b0), .tr_post(8'b0),
    .tr_rearm(1'b0), .tr_rd_addr(4'b0)
  );
endmodule
