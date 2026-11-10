(() => {
 document.querySelectorAll('.ds-card-image img,.ds-detail-image').forEach(img=>{
   const missing=()=>{if(img.dataset.handled)return;img.dataset.handled='yes';img.hidden=true;
     const message=document.createElement('span');message.className='ds-image-unavailable';message.textContent='Property photo unavailable';img.insertAdjacentElement('afterend',message);};
   img.addEventListener('error',missing);if(img.complete&&!img.naturalWidth)missing();
 });
 const toggle=document.querySelector('.ds-menu'), nav=document.getElementById('ds-links');
 if(toggle&&nav)toggle.addEventListener('click',()=>{const open=nav.classList.toggle('open');toggle.setAttribute('aria-expanded',String(open));});
 const mapEl=document.getElementById('travel-map'),data=document.getElementById('map-points');
 if(!mapEl||!data)return;
 const fallback=document.getElementById('map-fallback');
 const showFallback=()=>{mapEl.hidden=true;if(fallback)fallback.hidden=false;};
 if(!window.L){showFallback();return;}
 mapEl.replaceChildren();
 const points=JSON.parse(data.textContent);
 const map=L.map(mapEl).setView([Number(mapEl.dataset.lat),Number(mapEl.dataset.lng)],7);
 // A provider may return a valid image with HTTP 403. Check the status before
 // displaying it, so a blocked response cannot become a grid of error images.
 // Fetch uses normal browser caching; no proxy, retry, or cache-busting URL.
 const pendingTiles=new WeakMap();
 const MapTiles=L.TileLayer.extend({createTile(coords,done){
   const tile=document.createElement('img');
   tile.alt='';tile.setAttribute('role','presentation');
   const state={controller:new AbortController(),objectUrl:null};
   pendingTiles.set(tile,state);
   const release=()=>{if(state.objectUrl){URL.revokeObjectURL(state.objectUrl);state.objectUrl=null;}};
   tile.onload=()=>{release();done(null,tile);};
   tile.onerror=()=>{release();done(new Error('Map tile could not be displayed.'),tile);};
   fetch(this.getTileUrl(coords),{credentials:'omit',referrerPolicy:'strict-origin-when-cross-origin',signal:state.controller.signal})
    .then(response=>{if(!response.ok)throw new Error('Map tile unavailable.');return response.blob();})
    .then(blob=>{if(state.controller.signal.aborted)return;state.objectUrl=URL.createObjectURL(blob);tile.src=state.objectUrl;})
    .catch(error=>{if(!state.controller.signal.aborted){release();done(error,tile);}});
   return tile;
 }});
 const tiles=new MapTiles('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:18,updateWhenIdle:true,updateWhenZooming:false,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'});
 tiles.on('tileunload',event=>{
   const state=pendingTiles.get(event.tile);if(!state)return;
   state.controller.abort();event.tile.onload=null;event.tile.onerror=null;
   if(state.objectUrl)URL.revokeObjectURL(state.objectUrl);
   pendingTiles.delete(event.tile);
 });
 tiles.once('tileerror',()=>{showFallback();window.setTimeout(()=>map.remove(),0);});
 const bounds=[];
 points.forEach(point=>{if(!Number.isFinite(point.lat)||!Number.isFinite(point.lng))return;
  const node=document.createElement('div'),name=document.createElement('strong'),link=document.createElement('a');
  name.textContent=point.name;link.href=point.url;link.textContent='View '+point.kind.toLowerCase()+' →';
  node.append(name,document.createElement('br'),link);
  L.marker([point.lat,point.lng]).addTo(map).bindPopup(node);bounds.push([point.lat,point.lng]);
 });
 if(bounds.length)map.fitBounds(bounds,{padding:[45,45],maxZoom:13});
 // Add tiles after fitting markers to avoid fetching an unused initial view.
 tiles.addTo(map);
})();
