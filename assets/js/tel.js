(function(){
 if(!matchMedia('(hover:hover) and (pointer:fine)').matches)return;
 var t;function zeig(txt){if(!t){t=document.createElement('div');t.className='tel-toast';t.setAttribute('role','status');document.body.appendChild(t)}
  t.textContent=txt;t.classList.add('an');clearTimeout(t._h);t._h=setTimeout(function(){t.classList.remove('an')},2600)}
 document.addEventListener('click',function(e){
  var a=e.target.closest('a[href^="tel:"]');if(!a)return;e.preventDefault();
  var n='02133 930930';
  function ok(){zeig('Nummer kopiert: '+n)}
  if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(n).then(ok,function(){zeig('Rufen Sie uns an: '+n)})}else{zeig('Rufen Sie uns an: '+n)}
 });
})();
