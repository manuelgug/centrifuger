#ifndef _LSONG_DEFS_HEADER
#define _LSONG_DEFS_HEADER

#include <stdint.h>

//#define DEBUG

#define CENTRIFUGER_VERSION "1.2.2-r390"

#define SAMPLE_SHEET_SEPARATOR_READ_ID "__centrifuger_sample_sheet_separator__"

#define ABS(x) (((x)>(0))?(x):(-(x)))

struct _pair
{
	int a, b ;
} ;

struct _pair64
{
	int64_t a, b ;
} ;

struct _triple
{
	int a, b, c ;
} ;
#endif
