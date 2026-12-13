// Offline-only worker. Browser builds never load Node or meshoptimizer.
const {MeshoptSimplifier:mesh}=require('meshoptimizer');
async function main(){
  await mesh.ready;
  let pending=Buffer.alloc(0);
  for await (const block of process.stdin) {
    pending=Buffer.concat([pending,block]);
    while(pending.length>=16){
      const n=pending.readUInt32LE(0),m=pending.readUInt32LE(4);
      const bytes=16+n*48+m*4;
      if(pending.length<bytes)break;
      const target=pending.readUInt32LE(8),err=pending.readFloatLE(12);
      const v=new Float32Array(pending.buffer,pending.byteOffset+16,n*12);
      const f=new Uint32Array(pending.buffer,pending.byteOffset+16+n*48,m);
      const attributes=new Float32Array(n*9);
      // Keep sharp normals, texture boundaries, painted trim and role tags.
      for(let i=0;i<n;i++)for(let j=0;j<9;j++)attributes[i*9+j]=v[i*12+3+j];
      const [idx,error]=mesh.simplifyWithAttributes(f,v,12,attributes,9,
        [.011,.011,.011,.012,.012,.012,.25,.05,.05],null,target,err,[]);
      const header=Buffer.alloc(8);header.writeUInt32LE(idx.length,0);header.writeFloatLE(error,4);
      process.stdout.write(header);
      process.stdout.write(Buffer.from(idx.buffer,idx.byteOffset,idx.byteLength));
      pending=pending.subarray(bytes);
    }
  }
}
main().catch(e=>{console.error(e);process.exitCode=1});
