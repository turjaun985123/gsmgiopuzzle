/* Exhaust every static letter -> bit map for a fixed 256-letter payload.
 * Gray code flips one letter class at a time. Elliptic-curve addition updates
 * kG exactly; direct scalar multiplication independently checks checkpoints.
 * Only raw 32-byte scalars are tested. No AES or hashing of the secret here.
 */
#define _POSIX_C_SOURCE 200809L
#include <secp256k1.h>
#include <openssl/sha.h>
#include <openssl/ripemd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct { unsigned char h[20]; char label[128]; } target;
static const unsigned char order[32] = {
  0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xff,0xfe,
  0xba,0xae,0xdc,0xe6,0xaf,0x48,0xa0,0x3b,0xbf,0xd2,0x5e,0x8c,0xd0,0x36,0x41,0x41};

static void hexprint(const unsigned char *b, size_t n) {
  for (size_t i=0;i<n;i++) printf("%02x",b[i]);
}
static double seconds(void) {
  struct timespec ts; clock_gettime(CLOCK_MONOTONIC,&ts);
  return ts.tv_sec + ts.tv_nsec / 1e9;
}
static int valid(const unsigned char *s) {
  unsigned char nonzero=0; for(int i=0;i<32;i++) nonzero|=s[i];
  return nonzero && memcmp(s,order,32)<0;
}

int main(int argc,char **argv) {
  if(argc!=5) {fprintf(stderr,"usage: partition_scan payload targets forward|reverse limit\n");return 2;}
  char source[258], alphabet[27]={0};
  FILE *f=fopen(argv[1],"r"); if(!f || !fgets(source,sizeof source,f)) return 2;
  fclose(f); source[strcspn(source,"\r\n")]=0;
  if(strlen(source)!=256) return 2;
  int reverse=strcmp(argv[3],"reverse")==0;
  if(!reverse && strcmp(argv[3],"forward")) return 2;
  int present[26]={0}, indices[26], m=0;
  for(int i=0;i<256;i++) {if(source[i]<'A'||source[i]>'Z')return 2;present[source[i]-'A']=1;}
  for(int i=0;i<26;i++) if(present[i]) {indices[i]=m;alphabet[m++]='A'+i;}
  if(m>24) return 2;
  uint64_t total=UINT64_C(1)<<m, limit=strtoull(argv[4],NULL,10);
  if(limit==0 || limit>total) limit=total;
  unsigned char weights[26][32]={{0}}, scalar[32]={0};
  for(int i=0;i<256;i++) {
    int p=reverse ? 255-i : i;
    weights[indices[source[i]-'A']][p/8] |= 1u<<(7-p%8);
  }
  target targets[32]; int nt=0; char h[41], label[128];
  f=fopen(argv[2],"r");if(!f)return 2;
  while(fscanf(f,"%40s %127s",h,label)==2) {
    if(nt>=32||strlen(h)!=40)return 2;
    for(int j=0;j<20;j++){unsigned int v;if(sscanf(h+2*j,"%2x",&v)!=1)return 2;targets[nt].h[j]=v;}
    strcpy(targets[nt++].label,label);
  }
  fclose(f);
  secp256k1_context *ctx=secp256k1_context_create(SECP256K1_CONTEXT_NONE);
  secp256k1_pubkey positive[26],negative[26],point;
  for(int j=0;j<m;j++) {
    if(!secp256k1_ec_pubkey_create(ctx,&positive[j],weights[j]))return 3;
    negative[j]=positive[j];
    if(!secp256k1_ec_pubkey_negate(ctx,&negative[j]))return 3;
  }
  uint64_t valid_count=0, invalid_count=1, hit_count=0, checks=0;
  int have_point=0; double start=seconds();
  for(uint64_t step=1;step<limit;step++) {
    uint64_t gray=step^(step>>1); int j=__builtin_ctzll(step);
    for(int k=0;k<32;k++)scalar[k]^=weights[j][k];
    const secp256k1_pubkey *delta=(gray&(UINT64_C(1)<<j))?&positive[j]:&negative[j];
    if(have_point) {
      secp256k1_pubkey next; const secp256k1_pubkey *addends[2]={&point,delta};
      have_point=secp256k1_ec_pubkey_combine(ctx,&next,addends,2);
      point=next;
    } else have_point=secp256k1_ec_pubkey_create(ctx,&point,scalar);
    if(!valid(scalar)) {invalid_count++;continue;}
    if(!have_point){fprintf(stderr,"lost nonzero point at %llu\n",(unsigned long long)step);return 3;}
    valid_count++;
    unsigned char pub[65],digest[32],hash160[20];size_t len=65;
    if(!secp256k1_ec_pubkey_serialize(ctx,pub,&len,&point,SECP256K1_EC_UNCOMPRESSED))return 3;
    if(step<=32 || (step&65535)==0) {
      secp256k1_pubkey direct;unsigned char check[65];size_t checklen=65;
      if(!secp256k1_ec_pubkey_create(ctx,&direct,scalar) ||
         !secp256k1_ec_pubkey_serialize(ctx,check,&checklen,&direct,SECP256K1_EC_UNCOMPRESSED) ||
         memcmp(pub,check,65)) {fprintf(stderr,"checkpoint mismatch\n");return 3;}
      checks++;
    }
    for(int compressed=0;compressed<=1;compressed++) {
      if(compressed) {pub[0]=2+(pub[64]&1);len=33;}
      SHA256(pub,len,digest);RIPEMD160(digest,32,hash160);
      for(int t=0;t<nt;t++) if(!memcmp(hash160,targets[t].h,20)) {
        printf("{\"type\":\"hit\",\"label\":\"%s\",\"order\":\"%s\",\"step\":%llu,\"mask\":%llu,\"compressed\":%s,\"key_hex\":\"",
          targets[t].label,argv[3],(unsigned long long)step,(unsigned long long)gray,compressed?"true":"false");
        hexprint(scalar,32);printf("\"}\n");fflush(stdout);hit_count++;
      }
    }
    if((step&1048575)==0) {
      fprintf(stderr,"%s: %llu / %llu partitions, %.2f seconds\n",argv[3],(unsigned long long)step,(unsigned long long)limit,seconds()-start);
      fflush(stderr);
    }
  }
  printf("{\"type\":\"summary\",\"order\":\"%s\",\"alphabet\":\"%s\",\"mappings_visited\":%llu,\"valid_scalars\":%llu,\"invalid_scalars\":%llu,\"serializations_per_scalar\":2,\"direct_multiplication_checks\":%llu,\"hits\":%llu,\"seconds\":%.6f}\n",
    argv[3],alphabet,(unsigned long long)limit,(unsigned long long)valid_count,(unsigned long long)invalid_count,
    (unsigned long long)checks,(unsigned long long)hit_count,seconds()-start);
  secp256k1_context_destroy(ctx);return 0;
}
