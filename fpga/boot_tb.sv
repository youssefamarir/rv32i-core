`timescale 1ns/1ps
module boot_tb;
  reg clk = 0, rst = 1;
  wire [31:0] signature;
  wire written, done;
  artix_top dut(.*);
  always #12.5 clk = ~clk;
  initial begin
    repeat (10) @(negedge clk);
    rst = 0;
    repeat (50) @(negedge clk);
    rst = 1;
    repeat (3) @(negedge clk);
    if ({done,written,signature} !== 34'b0) $fatal(1,"reset failed");
    rst = 0;
    repeat (15000) begin
      @(negedge clk);
      if (done === 1) begin
        if (!written || signature !== 32'h742f8832) $fatal(1,"bad signature");
        $display("PASS boot and restart %h",signature);
        $finish;
      end
    end
    $fatal(1,"timeout");
  end
endmodule
