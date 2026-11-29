// R603 krok 2: czy liczniki PMU Cortex-A72 daja sie czytac per watek (z jadrem) przez perf_event_open.
// Watek przypiety do rdzenia 3 dotyka N stron w petli; licznik l1d_tlb_refill musi rosnac z N.
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>

static int open_raw(uint64_t cfg, int group) {
  struct perf_event_attr a;
  memset(&a, 0, sizeof a);
  a.size = sizeof a;
  a.type = PERF_TYPE_RAW;
  a.config = cfg;
  a.disabled = group == -1;
  a.exclude_kernel = 0;
  a.exclude_hv = 1;
  a.read_format = PERF_FORMAT_GROUP;
  return (int)syscall(SYS_perf_event_open, &a, 0, -1, group, 0);
}

int main(void) {
  cpu_set_t set;
  CPU_ZERO(&set);
  CPU_SET(3, &set);
  if (sched_setaffinity(0, sizeof set, &set)) perror("affinity");
  // 0x05 L1D_TLB_REFILL, 0x17 L2D_CACHE_REFILL, 0x08 INST_RETIRED
  int g = open_raw(0x05, -1);
  if (g < 0) { perror("perf_event_open leader"); return 1; }
  int f2 = open_raw(0x17, g), f3 = open_raw(0x08, g);
  if (f2 < 0 || f3 < 0) { perror("perf_event_open member"); return 1; }
  ioctl(g, PERF_EVENT_IOC_ENABLE, PERF_IOC_FLAG_GROUP);
  size_t pages = 4096;
  volatile char *buf = mmap(NULL, pages * 4096, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_POPULATE, -1, 0);
  for (size_t n = 16; n <= pages; n *= 4) {
    uint64_t v0[4], v1[4];
    read(g, v0, sizeof v0);
    for (int rep = 0; rep < 100; rep++)
      for (size_t i = 0; i < n; i++) buf[i * 4096] += 1;
    read(g, v1, sizeof v1);
    printf("pages=%5zu  l1d_tlb_refill/rep=%8.1f  l2d_cache_refill/rep=%8.1f  inst/rep=%9.1f\n", n,
           (v1[1] - v0[1]) / 100.0, (v1[2] - v0[2]) / 100.0, (v1[3] - v0[3]) / 100.0);
  }
  return 0;
}
