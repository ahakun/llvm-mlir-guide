#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

// The struct MLIR uses for a 2-D memref once it is lowered to LLVM.
typedef struct {
  float *allocated, *aligned;
  int64_t offset, sizes[2], strides[2];
} MemRef2D;

// Each memref argument arrives as its seven fields, one after the other.
MemRef2D kernel(float *a_allocated, float *a_aligned, int64_t a_offset,
                int64_t a_size0, int64_t a_size1, int64_t a_stride0,
                int64_t a_stride1, float *b_allocated, float *b_aligned,
                int64_t b_offset, int64_t b_size0, int64_t b_size1,
                int64_t b_stride0, int64_t b_stride1);

int main(void) {
  float a[3] = {1, -5, 3};
  float b[3] = {2, 2, -1};
  MemRef2D r = kernel(a, a, 0, 1, 3, 3, 1, b, b, 0, 1, 3, 3, 1);
  printf("%g %g %g\n", r.aligned[0], r.aligned[1], r.aligned[2]);
  free(r.allocated);
  return 0;
}
