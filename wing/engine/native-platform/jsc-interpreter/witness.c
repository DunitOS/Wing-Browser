#include <JavaScriptCore/JavaScript.h>
#include <stdio.h>
#include <string.h>

/* Existing native Dunit main-stack request ABI; no kernel changes. */
__asm__(".section .note.dunit.stack,\"a\",@note\n"
        ".balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n.balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");

static int expect(JSGlobalContextRef ctx,const char* source,const char* wanted) {
  JSStringRef script=JSStringCreateWithUTF8CString(source);
  JSValueRef exception=NULL;
  JSValueRef value=JSEvaluateScript(ctx,script,NULL,NULL,1,&exception);
  JSStringRelease(script);
  if(exception || !value){puts("JSC_NATIVE_EVAL_FAIL");return 0;}
  JSStringRef text=JSValueToStringCopy(ctx,value,&exception);
  if(exception || !text){puts("JSC_NATIVE_STRING_FAIL");return 0;}
  char out[128]={0};size_t n=JSStringGetUTF8CString(text,out,sizeof(out));JSStringRelease(text);
  if(n==0||strcmp(out,wanted)){printf("JSC_NATIVE_VALUE_FAIL %s\n",out);return 0;}
  return 1;
}
int main(void) {
  JSGlobalContextRef ctx=JSGlobalContextCreate(NULL);
  if(!ctx)return 1;
  if(!expect(ctx,"1+2*3","7"))return 2;
  puts("JSC_NATIVE_ARITHMETIC_PASS");
  if(!expect(ctx,"JSON.stringify([1,2,3].map(x=>x*x))","[1,4,9]"))return 3;
  puts("JSC_NATIVE_ARRAY_JSON_PASS");
  if(!expect(ctx,"/^[a-z]+$/u.test('dunit')","true"))return 4;
  puts("JSC_NATIVE_REGEXP_PASS");
  if(!expect(ctx,"(()=>{const o={a:5};const get=()=>o.a;return get()+8})()","13"))return 5;
  puts("JSC_NATIVE_CLOSURE_PASS");
  JSGlobalContextRelease(ctx);return 0;
}
