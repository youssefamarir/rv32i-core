module branch_proof(input [31:0] a,b, input [2:0] f);
  wire take;
  rv_branch dut(f,a,b,take);
  wire lt = a < b;
  wire slt = a[31] != b[31] ? a[31] : lt;
  wire expected = f[2] ? ((f[1] ? lt : slt) ^ f[0]) :
                  (!f[1] && ((a == b) ^ f[0]));
  always @* assert(take == expected);
endmodule
