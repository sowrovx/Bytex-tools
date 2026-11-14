export class Archive{
 constructor(limit){this.worker=new Worker(new URL('zip-worker.js',import.meta.url));this.limit=limit;}
 request(data,transfer=[]){if(this.destroyed)return Promise.reject(new DOMException('Cancelled','AbortError'));return new Promise((resolve,reject)=>{this.reject=reject;this.worker.onmessage=({data})=>{this.reject=null;data.type==='error'?reject(new Error(data.message)):resolve(data);};this.worker.onerror=e=>{e.preventDefault();this.reject=null;reject(new Error('ZIP worker failed. Retry with fewer pages.'));};this.worker.postMessage(data,transfer);});}
 async start(){await this.request({type:'start',limit:this.limit});}
 async add(name,blob){const bytes=await blob.arrayBuffer();await this.request({type:'add',name,bytes},[bytes]);}
 async finish(){return (await this.request({type:'finish'})).bytes;}
 destroy(){this.destroyed=true;this.worker.terminate();this.reject?.(new DOMException('Cancelled','AbortError'));this.reject=null;}
}
