(function(){
var d=document.documentElement,ua=navigator.userAgent,
s=Math.min(screen.width,screen.height)+"x"+Math.max(screen.width,screen.height),
dev=/iPhone|iPod/.test(ua)?(/^(393x852|430x932|402x874|440x956|420x912)$/.test(s)?"island":"notch")
:/Android/.test(ua)?"android":/iPad/.test(ua)||(/Macintosh/.test(ua)&&navigator.maxTouchPoints>1)?"tablet"
:/Macintosh/.test(ua)?"mac":"laptop";
d.dataset.device=dev;
var spring="cubic-bezier(.34,1.45,.5,1)",out="cubic-bezier(.16,1,.3,1)",end={opacity:1,transform:"none"};
/* har device ki apni motion: [duration, easing, start, end] */
var M={
notch:[850,spring,function(){return{opacity:0,transform:"translateY(60px) scale(.92)",filter:"blur(10px)"}},{filter:"blur(0)"}],
island:[950,out,function(){return{opacity:0,transform:"translateY(-30px) scale(.85)",clipPath:"inset(42% 32% 42% 32% round 99px)"}},{clipPath:"inset(0% 0% 0% 0% round 16px)"}],
android:[650,"cubic-bezier(.05,.7,.1,1)",function(i){return{opacity:0,transform:"translateX("+(i%2?70:-70)+"px) scale(.96)"}},{}],
mac:[1100,out,function(){return{opacity:0,transform:"perspective(1000px) rotateX(-40deg) translateY(50px)",transformOrigin:"top"}},{transformOrigin:"top"}],
laptop:[900,out,function(){return{opacity:0,transform:"translateX(-30px)",clipPath:"inset(0% 100% 0% 0%)"}},{clipPath:"inset(0% 0% 0% 0%)"}],
tablet:[800,spring,function(){return{opacity:0,transform:"scale(.88) translateY(30px)"}},{}]};
document.addEventListener("DOMContentLoaded",function(){
var still=matchMedia("(prefers-reduced-motion: reduce)").matches,m=M[dev],
cards=".welcome-card,.highlight-card,.facility-card,.dashboard-card,.notice";
function $(q){return [].slice.call(document.querySelectorAll(q))}
/* cookie notice */
if(!/(^|; )atsbv_ok=1/.test(document.cookie)){
 var c=document.createElement("div");c.id="fxcookie";
 c.innerHTML="<p>Hum sirf login security ke liye zaroori cookies use karte hain.</p><button type='button'>Theek hai</button>";
 c.lastChild.onclick=function(){document.cookie="atsbv_ok=1; Max-Age=31536000; Path=/; SameSite=Lax"+(location.protocol=="https:"?"; Secure":"");c.remove()};
 document.body.appendChild(c)}
if(still||!d.animate)return;
function play(el,i,delay){el.style.opacity="";
 el.animate([m[2](i),Object.assign({},end,m[3])],{duration:m[0],easing:m[1],delay:delay,fill:"backwards"})}
var all=$(".section-heading,.welcome-grid>div,.highlight-card,.facility-card,.dashboard-card,.principal-photo,.principal-message,.notice,.teacher-table-card,.form-card,.login-card,.footer-grid>div,.admin-welcome");
if("IntersectionObserver" in window){
 var io=new IntersectionObserver(function(es){var n=0;es.forEach(function(e){if(e.isIntersecting){io.unobserve(e.target);play(e.target,n,n++*90)}})},{threshold:.08});
 all.forEach(function(el){el.style.opacity="0";io.observe(el)})}
var h=document.querySelector(".header");
if(h){var f={notch:{transform:"translateY(-110%)"},island:{clipPath:"inset(10% 38% 10% 38% round 99px)",transform:"scale(.9)"},android:{transform:"translateY(-100%)"},mac:{opacity:0,filter:"blur(14px)",transform:"scale(1.04)"}}[dev]||{opacity:0,transform:"translateY(-24px)"};
 h.animate([f,Object.assign({},end,dev=="island"?{clipPath:"inset(0% 0% 0% 0% round 0px)"}:dev=="mac"?{filter:"blur(0)"}:{})],{duration:m[0],easing:m[1],fill:"backwards"})}
var bar=document.createElement("div");bar.id="fxbar";document.body.appendChild(bar);
var tick;function prog(){tick=0;var max=d.scrollHeight-innerHeight;bar.style.setProperty("--p",max>0?scrollY/max:0)}
addEventListener("scroll",function(){tick=tick||requestAnimationFrame(prog)},{passive:true});prog();
if(document.querySelector(".login-error")){var l=document.querySelector(".login-card");l&&l.animate({transform:["none","translateX(-12px)","translateX(10px)","translateX(-6px)","none"]},{duration:450,delay:m[0]})}
$(cards).forEach(function(el){
 if(dev=="mac"||dev=="laptop"){
  el.addEventListener("pointermove",function(e){var r=el.getBoundingClientRect(),x=(e.clientX-r.left)/r.width,y=(e.clientY-r.top)/r.height;
   if(dev=="mac")el.style.transform="perspective(800px) rotateY("+(x-.5)*10+"deg) rotateX("+(.5-y)*10+"deg) translateY(-6px)";
   else el.style.backgroundImage="radial-gradient(220px at "+x*100+"% "+y*100+"%,rgba(227,74,53,.16),transparent)"});
  el.addEventListener("pointerleave",function(){el.style.transform=el.style.backgroundImage=""});
 }else el.addEventListener("pointerdown",function(){
  el.animate(dev=="android"?{boxShadow:["0 0 0 0 rgba(227,74,53,.45)","0 0 0 14px rgba(227,74,53,0)"]}:{transform:["none","scale(.95)","scale(1.02)","none"]},{duration:450,easing:"ease-out"})})
});
});
})();
