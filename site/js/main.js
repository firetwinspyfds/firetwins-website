(function(){
  var t=document.querySelector('.nav-toggle'),n=document.getElementById('site-nav');
  if(t&&n){t.addEventListener('click',function(){var o=n.classList.toggle('open');t.setAttribute('aria-expanded',o);});}
  var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
  var c=navigator.connection||{};var save=c.saveData||/(^|-)2g$/.test(c.effectiveType||'');
  document.querySelectorAll('.media').forEach(function(fig){
    var v=fig.querySelector('video'),b=fig.querySelector('.vbtn');if(!v)return;
    function load(){v.querySelectorAll('source[data-src]').forEach(function(s){s.src=s.dataset.src;s.removeAttribute('data-src');});v.load();}
    function setBtn(){if(b){b.textContent=v.paused?'Play':'Pause';b.setAttribute('aria-label',v.paused?'Play animation':'Pause animation');}}
    if(b){b.hidden=false;v.removeAttribute('controls');
      b.addEventListener('click',function(){if(!v.querySelector('source').src){load();}if(v.paused){v.play();}else{v.pause();}});
      v.addEventListener('play',setBtn);v.addEventListener('pause',setBtn);}
    if(reduce||save){setBtn();if(b)b.textContent='Play';return;}
    if(!('IntersectionObserver' in window)){return;}
    var io=new IntersectionObserver(function(es){es.forEach(function(e){
      if(e.isIntersecting){if(!v.querySelector('source').src){load();}var p=v.play();if(p&&p.catch){p.catch(function(){});}}
      else{v.pause();}});},{threshold:0.25});
    io.observe(v);
  });
  var sl=document.querySelector('.slider');
  if(sl){
    var slides=[].slice.call(sl.querySelectorAll('.slide')),ui=sl.querySelector('.slider-ui'),dots=sl.querySelector('.s-dots'),pb=sl.querySelector('.s-pause');
    var cur=0,timer=null,DUR=7000,userPaused=reduce||save,hover=false;
    sl.style.setProperty('--dur',(DUR/1000)+'s');
    slides.forEach(function(sd,i){var d=document.createElement('button');d.type='button';d.setAttribute('aria-label','Go to slide '+(i+1));d.addEventListener('click',function(){go(i);});dots.appendChild(d);});
    ui.hidden=false;
    function vids(sd){return sd.querySelectorAll('video.slide-video');}
    function loadV(v){if(!v.querySelector('source').src){v.querySelectorAll('source[data-src]').forEach(function(s){s.src=s.dataset.src;s.removeAttribute('data-src');});v.load();}}
    function go(i){
      cur=(i+slides.length)%slides.length;
      slides.forEach(function(sd,k){var on=k===cur;sd.classList.toggle('on',on);sd.setAttribute('aria-hidden',on?'false':'true');
        vids(sd).forEach(function(v){if(on&&!reduce&&!save){loadV(v);var p=v.play();if(p&&p.catch)p.catch(function(){});}else{v.pause();}});});
      [].forEach.call(dots.children,function(d,k){d.removeAttribute('aria-current');if(k===cur){void d.offsetWidth;d.setAttribute('aria-current','true');}});
      arm();
    }
    function arm(){clearTimeout(timer);if(!userPaused&&!hover){timer=setTimeout(function(){go(cur+1);},DUR);}sl.classList.toggle('paused',userPaused||hover);}
    sl.querySelector('.s-prev').addEventListener('click',function(){go(cur-1);});
    sl.querySelector('.s-next').addEventListener('click',function(){go(cur+1);});
    pb.addEventListener('click',function(){userPaused=!userPaused;pb.textContent=userPaused?'Play':'Pause';pb.setAttribute('aria-label',userPaused?'Play slideshow':'Pause slideshow');arm();});
    sl.addEventListener('mouseenter',function(){hover=true;arm();});
    sl.addEventListener('mouseleave',function(){hover=false;arm();});
    sl.addEventListener('focusin',function(){hover=true;arm();});
    sl.addEventListener('focusout',function(){hover=false;arm();});
    sl.addEventListener('keydown',function(e){if(e.key==='ArrowLeft'){go(cur-1);}else if(e.key==='ArrowRight'){go(cur+1);}});
    if(userPaused){pb.textContent='Play';}
    go(0);
  }
})();
