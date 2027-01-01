#include <JavaScriptCore/JavaScript.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
__asm__(".section .note.dunit.stack,\"a\",@note\n.balign 4\n.long 6,16,0x4453544b\n.asciz \"DUNIT\"\n.balign 4\n.long 1,0\n.quad 1048576\n.balign 4\n.previous\n");
static int expect(JSGlobalContextRef c,const char *label,const char *src,const char *want){
 JSValueRef ex=NULL; JSStringRef s=JSStringCreateWithUTF8CString(src); JSValueRef v=JSEvaluateScript(c,s,NULL,NULL,1,&ex); JSStringRelease(s);
 if(ex||!v){char err[256]="<no result>"; if(ex){JSValueRef secondary=NULL; JSStringRef e=JSValueToStringCopy(c,ex,&secondary); if(e){JSStringGetUTF8CString(e,err,sizeof err); JSStringRelease(e);}} printf("JSC_IPINT_FAIL %s exception %s\n",label,err);return 0;}
 JSStringRef t=JSValueToStringCopy(c,v,&ex); char out[256]={0}; size_t n=t?JSStringGetUTF8CString(t,out,sizeof out):0; if(t)JSStringRelease(t);
 if(ex||!n||strcmp(out,want)){printf("JSC_IPINT_FAIL %s expected=%s got=%s\n",label,want,out);return 0;} puts(label); return 1;
}
int main(void){
 if(setenv("JSC_useJIT","false",1)||setenv("JSC_useWasm","true",1)||setenv("JSC_useWasmIPInt","true",1)||setenv("JSC_useWasmFastMemory","false",1)||setenv("JSC_useWasmFaultSignalHandler","false",1)||setenv("JSC_dumpOptions","2",1)) return 1;
 JSGlobalContextRef c=JSGlobalContextCreate(NULL); if(!c) return 2;
 int rc=3;
 if(!expect(c,"JSC_IPINT_JS_PASS","JSON.stringify([1+2*3,[1,2,3].map(x=>x*x),/^[a-z]+$/u.test('dunit')])","[7,[1,4,9],true]"))goto done;
 if(!expect(c,"JSC_IPINT_VALIDATE_PASS","var U=new Uint8Array([0,97,115,109,1,0,0,0,1,21,4,96,1,127,1,127,96,2,127,127,1,127,96,2,127,127,0,96,0,1,127,2,12,1,3,101,110,118,4,98,117,109,112,0,0,3,7,6,1,0,0,2,0,3,5,4,1,1,1,2,7,51,7,3,97,100,100,0,1,4,99,97,108,108,0,2,5,108,111,97,100,56,0,3,6,115,116,111,114,101,56,0,4,4,103,114,111,119,0,5,4,115,105,122,101,0,6,3,109,101,109,2,0,10,46,6,7,0,32,0,32,1,106,11,6,0,32,0,16,0,11,7,0,32,0,45,0,0,11,9,0,32,0,32,1,58,0,0,11,6,0,32,0,64,0,11,4,0,63,0,11]); var bad=U.subarray(0,7); var invalid=false;try{new WebAssembly.Module(bad)}catch(e){invalid=e instanceof WebAssembly.CompileError};var M=new WebAssembly.Module(U);JSON.stringify([WebAssembly.validate(U),WebAssembly.validate(bad),invalid,M instanceof WebAssembly.Module,WebAssembly.validate(new Uint8Array([0,97,115,109,1,0,0,0,5,4,1,3,1,2]))])","[true,false,true,true,false]"))goto done;
 if(!expect(c,"JSC_IPINT_IMPORT_PASS","var calls=0;var E=new WebAssembly.Instance(M,{env:{bump(x){++calls;return x+7}}}).exports;JSON.stringify([E.add(20,22),E.call(35),calls])","[42,42,1]"))goto done;
 if(!expect(c,"JSC_IPINT_BOUNDS_PASS","E.store8(65535,165);var tr=false;try{E.load8(65536)}catch(e){tr=e instanceof WebAssembly.RuntimeError};JSON.stringify([E.size(),E.mem.buffer.byteLength,E.load8(65535),tr,E.add(1,2)])","[1,65536,165,true,3]"))goto done;
 if(!expect(c,"JSC_IPINT_GROW_PASS","var old=E.mem.buffer;var growResult=E.grow(1);JSON.stringify([growResult,old.byteLength,E.size(),E.mem.buffer.byteLength,E.load8(65535),E.load8(65536)])","[1,0,2,131072,165,0]"))goto done;
 if(!expect(c,"JSC_IPINT_RECOVERY_PASS","E.store8(131071,99);var tr2=false;try{E.store8(131072,2)}catch(e){tr2=e instanceof WebAssembly.RuntimeError};JSON.stringify([tr2,E.grow(1),E.size(),E.load8(131071),E.call(5),calls,2+3])","[true,-1,2,99,12,2,5]"))goto done;
 rc=0;
 done: JSGlobalContextRelease(c); if(!rc)puts("JSC_IPINT_COMPLETE");return rc;
}
