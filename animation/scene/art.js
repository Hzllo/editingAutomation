// Local vector artwork, 720 x 1280. Coordinates are relative to the current group.
const c=document.querySelector('canvas').getContext('2d')
const ink='#102f35', deep='#08262e', cream='#fff7e4', mint='#6de8c5', gold='#ffc348', red='#fa643f', white='#fffdf5'
const pi=Math.PI, mix=(a,b,p)=>a+(b-a)*p
function group(x,y,k,angle,fn){
  c.save(); c.translate(x,y); c.rotate(angle); c.scale(k,k); fn(); c.restore()
}
function rect(x,y,w,h,color,r=0){
  c.fillStyle=color; c.beginPath(); c.roundRect(x,y,w,h,r); c.fill()
}
function dot(x,y,r,color){
  c.fillStyle=color; c.beginPath(); c.arc(x,y,r,0,2*pi); c.fill()
}
function poly(fill,...p){
  c.fillStyle=fill;c.beginPath()
  for(let i=0;i<p.length;i+=2)c.lineTo(p[i],p[i+1])
  c.closePath();c.fill()
}
function line(color,width,...p){
  c.beginPath();c.strokeStyle=color;c.lineWidth=width;c.lineCap='round';c.lineJoin='round'
  for(let i=0;i<p.length;i+=2)c.lineTo(p[i],p[i+1])
  c.stroke()
}
function text(s,x,y,size,color=ink,align='left',weight=700){
  c.font=weight+' '+size+'px "Helvetica Neue","PingFang SC",sans-serif'
  c.fillStyle=color;c.textAlign=align;c.textBaseline='middle';c.fillText(s,x,y)
}
function clip(x,y,w,h,r,fn){
  c.save();c.beginPath();c.roundRect(x,y,w,h,r);c.clip();fn();c.restore()
}
function gradient(y,h,a,b){
  const g=c.createLinearGradient(0,y,0,y+h);g.addColorStop(0,a);g.addColorStop(1,b);return g
}
function barcode(x,y,w,h,color=ink){
  for(let i=0;i<w-3;i+=5)rect(x+i,y,(i%7)%3+1,h,color)
}
function box(x,y,k,a=0){
  group(x,y,k,a,()=>{
    poly('#e58b31',-85,-52,12,-24,12,83,-85,49)
    poly('#b96225',12,-24,85,-58,85,45,12,83)
    poly('#ffcf72',-85,-52,-12,-88,85,-58,12,-24)
    poly('#fff1b8',-48,-42,26,-76,46,-70,-26,-35,-26,-4,-48,-10)
    poly('#f9aa41',-85,-52,12,-24,12,-17,-85,-46)
    group(-65,6,.9,.31,()=>{
      rect(0,0,61,36,cream,2);barcode(7,5,48,17);rect(7,26,30,3,ink)
    })
    for(const dx of [32,53])line('#532e1e',4,dx,36-dx*.4,dx,15-dx*.4,dx-5,22-dx*.4,dx,15-dx*.4,dx+5,21-dx*.4)
    line('#532e1e',4,25,32,62,15)
  })
}
function truck(x,y,k,d){
  group(x,y,k,0,()=>{
    rect(-126,-5,260,9,'#08181e85',6)
    rect(-119,-43,236,22,deep,5)
    group(0,1.3*Math.sin(d/8),1,0,()=>{
      rect(-126,-140,166,105,'#ef9f28',7)
      rect(-125,-140,162,95,gold,6)
      for(let i=-119;i<37;i+=10)rect(i,-135,2,80,'#ffdb77')
      poly(red,-126,-65,-61,-65,-40,-84,-126,-84)
      poly(ink,43,-105,88,-105,115,-62,129,-58,129,-27,43,-27)
      poly(red,43,-107,88,-107,115,-64,129,-59,129,-37,43,-37)
      poly(ink,55,-99,85,-99,105,-68,55,-68)
      poly('#78cec0',58,-96,83,-96,98,-72,58,-72)
      poly('#c2f2dc',70,-96,81,-96,68,-72,58,-72)
      rect(54,-62,16,5,deep,2);rect(117,-53,13,9,cream,2);rect(114,-37,19,10,'#8aa9a1',2)
      rect(-124,-52,160,7,cream)
      box(-39,-95,.39,-.05)
    })
    for(const wx of [-93,-44,85]){
      group(wx,-23,1,d/23,()=>{
        dot(0,0,24,deep);dot(0,0,14,'#9cb7ac');dot(0,0,7,ink)
        for(let j=0;j<4;j++)dot(10*Math.cos(j*pi/2),10*Math.sin(j*pi/2),2.2,cream)
      })
    }
  })
}
function depot(x,y,k,label){
  group(x,y,k,0,()=>{
    rect(-130,-143,260,143,'#e5e8cd')
    for(let i=-124;i<130;i+=11)rect(i,-143,3,139,'#bfd0bd')
    poly(ink,-145,-139,0,-199,145,-139)
    poly(red,-145,-139,0,-199,145,-139,145,-129,0,-184,-145,-129)
    rect(-139,-133,278,16,ink)
    rect(-86,-119,172,119,'#889f92');rect(-75,-106,150,106,ink)
    for(let i=0;i<4;i++)rect(-73,-105+i*11,146,9,'#537675')
    for(let side of [-1,1]){
      rect(107*side-7,-94,15,22,ink,3);dot(107*side,-84,5,gold)
      rect(107*side-6,-48,12,48,red,3)
    }
    text(label,0,-151,21,cream,'center')
  })
}
function landscape(w,d){
  rect(0,0,w,420,gradient(0,350,'#63cdc2','#ffedbb'))
  dot(w*.74,92,54,'#ffefac')
  for(let i=0;i<4;i++){
    let x=(i*250+135-d*.08)%1000
    if(x<0)x+=1000
    rect(x-120,70+i%3*34,97,14,'#fffbe8ae',12);rect(x-94,58+i%3*34,43,17,'#fffbe8ae',15)
  }
  for(let i=0;i<6;i++){
    let x=i*206-d*.16%206
    poly('#77b6a6',x-200,253,x,104+i%2*42,x+180,253)
    poly('#a8d3b3',x-200,253,x,104+i%2*42,x-62,253)
  }
  rect(0,232,w,90,'#96b574')
  for(let i=0;i<11;i++){
    let x=i*85-d*.4%85
    group(x,262,.58+(i%4)*.12,0,()=>{
      rect(-4,-80,8,86,'#664c35')
      for(let j=0;j<3;j++)poly(j===0?'#215e58':'#317c6b',-35+j*5,-16-j*23,0,-88-j*20,35-j*5,-16-j*23)
    })
  }
  rect(0,291,w,129,'#34525a');rect(0,291,w,6,cream)
  for(let i=0;i<8;i++)rect(i*119-d%119,357,65,6,gold,3)
  rect(0,404,w,5,cream)
}
function tick(x,y,k,color){
  group(x,y,k,0,()=>line(color,6,-13,0,-4,9,14,-10))
}
