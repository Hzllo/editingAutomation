const ease=gsap.parseEase("power2.inOut"),pop=gsap.parseEase("back.out(1.5)")
const phase=(t,start,len,curve=ease)=>curve(Math.max(0,Math.min(1,(t-start)/len)))
const linear=x=>x
function opening(t){
  const show=phase(t,.15,.5,pop)*(1-phase(t,1.63,.38))
  if(show)group(360,933,show,-.045,()=>{
    rect(-273,-47,546,94,gold,12)
    text('快递为什么还没动？',0,1,54,deep,'center')
  })
  const p=phase(t,1.76,.52,pop)*(1-phase(t,5.98,.39))
  if(!p)return
  const swipe=Math.max(0,t-2.15), u=swipe%.93, pull=phase(u,.05,.38)-phase(u,.55,.32)
  group(334,941,p,-.045,()=>{
    rect(-224,-79,448,161,deep,38);rect(-217,-72,434,147,'#a8b4b4',32)
    rect(-213,-68,426,139,deep,29);rect(-203,-59,406,120,cream,22)
    rect(-196,-21,11,46,ink,9)
    text('物流记录',-158,-21,24);text('暂无更新',-158,24,34)
    group(37,13*pull,1,swipe*6.75,()=>{
      for(let i=0;i<10;i++)group(0,0,1,i*pi/5,()=>{
        c.globalAlpha=(i+1)/10;rect(-4,-34,8,18,red,5)
      })
    })
    group(142,-36+35*pull,1+phase(t,4.91,.36,pop)*.12,-.94,()=>{
      rect(-31,-19,68,146,'#9d4931',34);rect(-30,-24,60,146,'#ffae75',30)
      rect(-18,-15,36,42,'#ffdcc0',16);line('#e78a53',4,-13,47,14,47)
      rect(-35,71,82,35,mint,14)
    })
    if(t>4.88)for(let i=-1;i<=1;i++)group(264,-24,1,i*.58,()=>line(gold,8,0,0,23+8*pull,0))
  })
}
function paper(t){
  rect(0,0,720,1280,gradient(0,1100,'#15444a',deep))
  for(let y=0;y<1280;y+=23)for(let x=10;x<720;x+=23)dot(x,y,1.1,'#edfff41c')
  line('#ffffff44',2,46,131,674,131)
  text(t<14.65?'假设情景':'美国 UPS  /  状态示意',46,93,28,mint)
  barcode(552,79,122,29,cream)
  rect(46,1157,628,4,'#ffffff33')
  rect(46,1157,628*(t-6)/29,4,mint)
}
function compare(t){
  text("一天没更新",46,213,69,cream)
  for(let i=0;i<2;i++){
    const enter=phase(t,6.55+i*.22,.72,pop)
    const active=i?phase(t,11.56,.46):phase(t,8.44,.46)*(1-phase(t,11.56,.46))
    const edge=i?mint:gold
    group(194+332*i,512,(.95+.05*active)*enter,0,()=>{
      rect(-155,-205,310,424,active>.3?edge:cream,22)
      clip(-147,-197,294,310,16,()=>group(-147,-197,1,0,()=>{
        if(!i){
          landscape(294,0);depot(147,239,.96,'仓 库')
          rect(0,240,294,84,'#ab9b82')
          box(94,255,.56);box(181,237,.74);box(179,168-70*(1-phase(t,8.7,.54,pop)),.43*phase(t,8.7,.54,pop))
        }else{
          const d=Math.max(0,t-11.58)*337
          group(0,-42,1,0,()=>landscape(294,d))
          truck(129+d*.12+250*phase(t,13.2,.7),279,.93,d)
        }
      }))
      text(i?'可能已上路':'可能未交接',0,166,40,ink,'center')
    })
  }
  c.save()
  c.globalAlpha=phase(t,6.69,.43)
  text("同一天，两种可能",51,855,40,cream)
  line(gold,6,51,904,51+310*phase(t,7.25,1),904)
  c.restore()
}
function records(t){
  text(t<16.72?'怎么分？':'看最后一条',46,215,68,cream)
  for(let i=0;i<2;i++){
    const p=phase(t,14.1+.16*i,.57,pop),h=phase(t,16.7+i*.19,.51)
    if(!p)continue
    group(360,388+226*i,p,0,()=>{
      rect(-312,-106,624,212,cream,16)
      dot(-312, -26,10,ink);dot(312,-26,10,ink)
      text(i?'B    /    物流记录':'A    /    物流记录',-277,-65,26)
      barcode(152,-80,123,29)
      c.setLineDash([7,8]);line('#c6bea7',2,-292,-26,292,-26);c.setLineDash([])
      rect(-280,-6,554*h,91,i?mint:gold,7)
      dot(-236,41,12,deep)
      text(i?'运输中':'已创建面单',-196,43,43)
      line(ink,5,221,40,251,40,238,27,251,40,238,53)
    })
  }
  text("美国件举例",48,864,37,mint)
}
function heading(i){
  text(i?'运输中':'已创建面单',46,218,69,cream)
  text(i?'Shipped / On the Way':'Label Created',48,294,34,i?mint:gold)
}
function label(t){
  heading(0)
  const fly=phase(t,21.23,1.82),arrive=phase(t,22.88,.41,pop)
  const zoom=phase(t,23.46,.7),q=phase(t,24.06,.58,pop)
  const x=183+348*fly,y=556-188*Math.sin(pi*fly)
  group(360,540,1-.15*zoom,0,()=>{
    line('#45716b',5,-179,0,179,0)
    line(gold,5,-179,0,-179+358*fly,0)
    for(let i of [-1,1]){
      const a=i*179
      dot(a,0,94,i<0?gold:arrive?mint:'#42706e')
      dot(a,0,87,deep)
      if(i>0)text('UPS',a,1,47,arrive?mint:cream,'center')
      else depot(a,43,.57,"")
      text(i<0?'寄件人':arrive?'资料已传达':'收件资料',a,141,32,cream,'center')
    }
  })
  const lift=phase(t,20.23,.5,pop)
  if(lift>0&&fly<1)group(x,y,lift*(1-phase(t,22.74,.3)),.17*Math.sin(t*7),()=>{
    for(let i=0;i<3;i++)line(gold,5,-66,-24+22*i,-66-42*fly,-24+22*i)
    rect(-52,-70,104,139,white,7);rect(-39,-51,50,12,red)
    for(let i=0;i<3;i++)rect(-39,-28+i*14,78-i*9,6,ink)
    barcode(-39,23,78,30)
  })
  group(168,851,.84+.42*zoom,0,()=>box(0,0,1))
  if(q)group(258,769,q,-.08+Math.sin(t*4)*.06,()=>{
    dot(0,0,47,red);text('?',0,3,67,cream,'center')
  })
  text(t<23.77?'实物包裹':'交接未知',310,861,36,zoom?gold:cream)
}
function road(t){
  heading(1)
  const p=phase(t,28.02,5.32,gsap.parseEase('power1.inOut'))
  const scan=phase(t,33.29,.58,linear),done=phase(t,33.81,.36,pop)
  clip(0,362,720,420,0,()=>group(0,362,1,0,()=>{
    landscape(720,2280*p)
    depot(557+1910*(1-p),291,1.06,'目的地分拨中心')
    truck(30+323*p,349,1.22,2603*p)
    if(scan>0&&scan<1){
      c.shadowColor=mint;c.shadowBlur=22
      line(white,6,185,156+202*scan,514,156+202*scan)
      rect(187,156,323,202*scan,'#3dfdb633')
    }
  }))
  line('#416c66',6,56,817,664,817);line(mint,6,56,817,56+p*608,817)
  dot(56,817,10,mint);dot(664,817,11,done?mint:cream);dot(56+p*608,817,14,gold)
  rect(49,861,622,113,'#021a21',30);rect(57,869,606,97,cream,24)
  rect(67,898,10,39,ink,7)
  text('物流记录',102,919,30)
  dot(309,917,25,done?'#11806a':ink)
  if(done)tick(309,917,done,white)
  else for(let dx=-10;dx<=10;dx+=10)dot(309+dx,917,2.6,white)
  text(done?'到站扫描':"运输中",360,920,40)
}
function closing(t){
  const pulse=phase(t,35.13,.55,pop)*(1-phase(t,37.36,.32))
  if(pulse)group(360,938,pulse,-.034,()=>{
    rect(-211,-48,422,96,mint,14);text('先看物流状态',0,1,53,ink,'center')
  })
  for(let i=0;i<2;i++){
    const p=phase(t,i?40.74:37.65,.48,pop)
    if(p)group(i?515:205,966,p,0,()=>{
      rect(-147,-57,294,114,i?mint:gold,16)
      text(i?'02    运输中':'01    已创建面单',0,-26,26,ink,'center')
      text(i?'看预计送达日':'问交接时间',0,19,39,ink,'center')
    })
  }
}
const chapters=[compare,records,label,road], cuts=[14,18.5,27.95]
function draw(t){
  c.clearRect(0,0,720,1280)
  if(t<6.26)return opening(t)
  if(t>=34.88)return closing(t)
  paper(t)
  let i=0
  while(i<cuts.length&&t>cuts[i]+.25)i++
  const a=i<cuts.length?phase(t,cuts[i]-.25,.5):0
  group(-720*a,0,1,0,()=>chapters[i](t))
  if(a>0)group(720*(1-a),0,1,0,()=>chapters[i+1](t))
}
const clock={get seconds(){return 0},set seconds(t){draw(t)}}
const duration=1270/29
draw(0)
window.__timelines={parcel:gsap.timeline({paused:true}).to(clock,{seconds:duration,duration,ease:'none'})}
