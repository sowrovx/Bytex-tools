/* Content validation and bounded native decoding. No UI or PDF dependency. */
(function(root){
  const LIMITS=Object.freeze({files:50,fileBytes:20*1048576,totalBytes:100*1048576,edge:12000,pixels:24000000,totalPixels:120000000,conversionBytes:64*1048576,totalConversions:100*1048576,outputBytes:150*1048576,deadline:120000});
  const invalid=()=>{throw new Error('Corrupt or unsupported image. Export a fresh JPG, PNG or WebP and try again.');};
  const animated=()=>{throw new Error('Animated or multi-picture images are not supported. Export one static frame as JPG, PNG or WebP first.');};
  const ascii=(b,p,n)=>String.fromCharCode(...b.subarray(p,p+n));
  function exif(bytes){
    let start=ascii(bytes,0,6)==='Exif\0\0'?6:0;
    if(bytes.length<start+8)return 1;
    const view=new DataView(bytes.buffer,bytes.byteOffset+start,bytes.length-start),little=ascii(bytes,start,2)==='II';
    if(!little&&ascii(bytes,start,2)!=='MM')return 1;
    if(view.getUint16(2,little)!==42)invalid();
    const offset=view.getUint32(4,little);
    if(offset+2>view.byteLength)invalid();
    const count=view.getUint16(offset,little);
    if(offset+2+count*12>view.byteLength)invalid();
    for(let i=0;i<count;i++){
      const p=offset+2+i*12;
      if(view.getUint16(p,little)===0x112){
        if(view.getUint16(p+2,little)!==3||view.getUint32(p+4,little)!==1)invalid();
        const orientation=view.getUint16(p+8,little);
        if(orientation<1||orientation>8)throw new Error('Invalid EXIF orientation. Export a fresh static image and try again.');
        return orientation;
      }
    }
    return 1;
  }
  function parse(bytes){
    const b=bytes,v=new DataView(b.buffer,b.byteOffset,b.byteLength),parts=[],notices=[];
    let type,rawWidth=0,rawHeight=0,orientation=1,components=3,bits=8,profiled=false;
    const setOrientation=value=>{if(orientation!==1&&value!==1&&orientation!==value)invalid();orientation=value;};
    if(b.length>=4&&b[0]===255&&b[1]===216&&b[2]===255){
      type='image/jpeg';parts.push(b.subarray(0,2));let p=2,foundScan=false;
      while(p<b.length){
        const markerStart=p;if(b[p++]!==255)invalid();while(b[p]===255)p++;
        const marker=b[p++];
        if(marker===0xd9)break;
        if(marker===0x01||(marker>=0xd0&&marker<=0xd7)){parts.push(b.subarray(markerStart,p));continue;}
        if(p+2>b.length)invalid();const length=v.getUint16(p),end=p+length;
        if(length<2||end>b.length)invalid();
        if(marker===0xe2&&ascii(b,p+2,4)==='MPF\0')animated();
        if(marker===0xe2&&ascii(b,p+2,12)==='ICC_PROFILE\0')profiled=true;
        const isExif=marker===0xe1&&ascii(b,p+2,6)==='Exif\0\0';
        if(isExif)setOrientation(exif(b.subarray(p+2,end)));else parts.push(b.subarray(markerStart,end));
        if([0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf].includes(marker)){
          if(length<8)invalid();bits=b[p+2];rawHeight=v.getUint16(p+3);rawWidth=v.getUint16(p+5);components=b[p+7];
        }
        p=end;
        if(marker===0xda){
          foundScan=true;parts.push(b.subarray(p));
          let endImage=-1;
          for(let i=p;i+1<b.length;i++)if(b[i]===255&&b[i+1]===217){endImage=i+2;break;}
          if(endImage<0)invalid();
          for(let i=endImage;i+1<b.length;i++)if(b[i]===255&&b[i+1]===216)animated();
          break;
        }
      }
      if(!foundScan||![1,3,4].includes(components)||bits!==8)invalid();
      if(components===4)notices.push('CMYK JPEG is converted once to full-resolution RGB PNG using browser color handling.');
    }else if(b.length>=24&&ascii(b,0,8)==='\x89PNG\r\n\x1a\n'){
      type='image/png';parts.push(b.subarray(0,8));let p=8,ended=false;
      while(p+12<=b.length){
        const length=v.getUint32(p),kind=ascii(b,p+4,4),end=p+12+length;if(end>b.length)invalid();
        if(['acTL','fcTL','fdAT'].includes(kind))animated();
        if(kind==='IHDR'){if(length!==13)invalid();rawWidth=v.getUint32(p+8);rawHeight=v.getUint32(p+12);bits=b[p+16];}
        if(['iCCP','gAMA','cHRM'].includes(kind))profiled=true;
        if(kind==='eXIf')setOrientation(exif(b.subarray(p+8,p+8+length)));else parts.push(b.subarray(p,end));
        p=end;if(kind==='IEND'){ended=true;break;}
      }
      if(!ended)invalid();if(bits===16)notices.push('16-bit PNG is embedded through the PDF library’s 8-bit RGB/alpha decoding path.');
    }else if(b.length>=20&&ascii(b,0,4)==='RIFF'&&ascii(b,8,4)==='WEBP'){
      type='image/webp';const endFile=v.getUint32(4,true)+8;if(endFile>b.length||endFile<20)invalid();let p=12,frame=false;
      while(p+8<=endFile){
        const kind=ascii(b,p,4),length=v.getUint32(p+4,true),data=p+8,end=data+length+(length%2);if(end>endFile)invalid();
        if(['ANIM','ANMF'].includes(kind))animated();
        if(kind==='VP8X'){
          if(length<10)invalid();if(b[data]&2)animated();
          rawWidth=1+b[data+4]+(b[data+5]<<8)+(b[data+6]<<16);rawHeight=1+b[data+7]+(b[data+8]<<8)+(b[data+9]<<16);
          const chunk=b.slice(p,end);chunk[8]&=~8;parts.push(chunk);
        }else if(kind==='EXIF')setOrientation(exif(b.subarray(data,data+length)));
        else{
          parts.push(b.subarray(p,end));
          if(kind==='VP8 '){if(length<10||ascii(b,data+3,3)!=='\x9d\x01\x2a')invalid();const w=v.getUint16(data+6,true)&0x3fff,h=v.getUint16(data+8,true)&0x3fff;if(rawWidth&&(rawWidth!==w||rawHeight!==h))invalid();rawWidth=w;rawHeight=h;frame=true;}
          if(kind==='VP8L'){if(length<5||b[data]!==0x2f)invalid();const w=1+b[data+1]+((b[data+2]&63)<<8),h=1+(b[data+2]>>6)+(b[data+3]<<2)+((b[data+4]&15)<<10);if(rawWidth&&(rawWidth!==w||rawHeight!==h))invalid();rawWidth=w;rawHeight=h;frame=true;}
        }
        p=end;
      }
      if(!frame||p!==endFile)invalid();
      const length=4+parts.reduce((n,p)=>n+p.length,0),header=new Uint8Array(12);header.set([82,73,70,70]);new DataView(header.buffer).setUint32(4,length,true);header.set([87,69,66,80],8);parts.unshift(header);
      notices.push('WebP is converted once to full-resolution PNG without additional lossy compression.');
    }else throw new Error('Unsupported image content. Choose a static JPG, PNG or WebP; renaming another format does not convert it.');
    if(!(rawWidth>0&&rawHeight>0))invalid();
    if(profiled&&!(type==='image/jpeg'&&components===4))notices.push('This color-profiled image is normalized once to full-resolution RGB/alpha PNG using browser color handling.');
    return {type,rawWidth,rawHeight,orientation,components,bits,profiled,parts,notices,width:orientation>=5?rawHeight:rawWidth,height:orientation>=5?rawWidth:rawHeight};
  }
  async function inspect(file,remainingPixels=LIMITS.totalPixels){
    if(!file.size||file.size>LIMITS.fileBytes)throw new Error('Each image must be nonempty and no larger than 20 MiB.');
    const bytes=new Uint8Array(await file.arrayBuffer()),info=parse(bytes);
    const pixels=info.rawWidth*info.rawHeight;
    if(info.rawWidth>LIMITS.edge||info.rawHeight>LIMITS.edge||pixels>LIMITS.pixels)throw new Error('Image exceeds 12,000 pixels per edge or 24 megapixels. Resize it before adding it.');
    if(pixels>remainingPixels)throw new Error('Total workload limit: 120 megapixels. Remove images and add this file again.');
    const blob=new Blob(info.parts,{type:info.type});let bitmap,canvas;
    try{
      bitmap=await createImageBitmap(blob,{imageOrientation:'from-image'});
      if(bitmap.width!==info.rawWidth||bitmap.height!==info.rawHeight)throw new Error('The browser could not decode consistent image dimensions. Export a fresh image and try again.');
      const draw=(width,height)=>{
        canvas=new OffscreenCanvas(width,height);const ctx=canvas.getContext('2d');if(!ctx)throw new Error('Canvas processing is unavailable. Use a current browser.');
        const matrix=ByteXImageLayout.orientationMatrix(info.orientation,info.rawWidth,info.rawHeight),sx=width/info.width,sy=height/info.height;
        ctx.setTransform(matrix[0]*sx,matrix[1]*sy,matrix[2]*sx,matrix[3]*sy,matrix[4]*sx,matrix[5]*sy);ctx.drawImage(bitmap,0,0);
        return canvas;
      };
      const scale=Math.min(1,320/Math.max(info.width,info.height));
      const thumb=await draw(Math.max(1,Math.round(info.width*scale)),Math.max(1,Math.round(info.height*scale))).convertToBlob({type:'image/png'});
      canvas.width=canvas.height=0;
      let prepared=null;
      if(info.type==='image/webp'||(info.type==='image/jpeg'&&info.components===4)||info.profiled){
        prepared=await draw(info.width,info.height).convertToBlob({type:'image/png'});
        if(prepared.size>LIMITS.conversionBytes)throw new Error('Full-resolution conversion exceeds 64 MiB. Resize this image before adding it.');
      }
      const digest=await crypto.subtle.digest('SHA-256',bytes),hash=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('');
      const {parts,...metadata}=info;
      return {...metadata,pixels,hash,thumb,prepared};
    }catch(error){if(/memory|allocation|resources/i.test(error.message||''))throw new Error('Image processing ran out of memory. Resize this source or retry with fewer images.');if(error.message?.includes('exceeds')||error.message?.includes('consistent')||error.message?.includes('Canvas'))throw error;throw new Error('This image could not be decoded. It may be corrupt or unsupported by this browser. Export a fresh static copy.');}
    finally{bitmap?.close();if(canvas)canvas.width=canvas.height=0;}
  }
  root.ByteXImageCodec=Object.freeze({LIMITS,parse,inspect});
})(globalThis);
