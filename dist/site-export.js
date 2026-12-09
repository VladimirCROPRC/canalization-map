function setupSiteExport({map,getManifest,loadPart,matchesName,setPanelCollapsed}){
  const select=document.getElementById("site-area");
  const download=document.getElementById("site-download");
  const notice=document.getElementById("site-export-status");
  const sidebar=document.getElementById("sidebar");
  let first,rectangle,bounds,selecting=false,collapsedBySelection=false,restoreDoubleClick=false;

  function finishSelection(){
    selecting=false;
    first=null;
    select.textContent="Selectează zona";
    select.setAttribute("aria-pressed","false");
    map.getContainer().classList.remove("site-area-selecting");
    if(restoreDoubleClick)map.doubleClickZoom.enable();
    if(collapsedBySelection){
      sidebar.classList.remove("site-export-picking");
      setPanelCollapsed(false);
    }
  }

  function cancelSelection(){
    finishSelection();
    rectangle?.remove();
    rectangle=null;
    notice.textContent="";
  }

  select.addEventListener("click",()=>{
    if(selecting){cancelSelection();return}
    rectangle?.remove();
    rectangle=null;
    bounds=null;
    download.disabled=true;
    selecting=true;
    select.textContent="Anulează selecția";
    select.setAttribute("aria-pressed","true");
    notice.textContent="Apasă două colțuri opuse pe hartă.";
    map.closePopup();
    map.getContainer().classList.add("site-area-selecting");
    restoreDoubleClick=map.doubleClickZoom.enabled();
    map.doubleClickZoom.disable();
    collapsedBySelection=window.matchMedia("(max-width:700px)").matches&&!sidebar.classList.contains("collapsed");
    if(collapsedBySelection){
      sidebar.classList.add("site-export-picking");
      setPanelCollapsed(true);
    }
  });

  map.on("mousemove",({latlng})=>{
    if(selecting&&first)rectangle.setBounds([first,latlng]);
  });
  map.on("click",({latlng})=>{
    if(!selecting)return;
    if(!first){
      first=latlng;
      rectangle=L.rectangle([first,first],{color:"#52e0ff",weight:2,fillOpacity:.12,interactive:false}).addTo(map);
      notice.textContent="Apasă colțul opus.";
      return;
    }
    if(first.lat===latlng.lat||first.lng===latlng.lng)return;
    rectangle.setBounds([first,latlng]);
    bounds=rectangle.getBounds();
    finishSelection();
    download.disabled=false;
    notice.textContent="Zonă selectată.";
  });
  document.addEventListener("keydown",event=>{
    if(selecting&&event.key==="Escape")cancelSelection();
  });

  download.addEventListener("click",async()=>{
    if(!bounds)return;
    download.disabled=true;
    select.disabled=true;
    notice.textContent="Se citesc punctele din zonă…";
    try{
      const layer=getManifest()?.layers.find(item=>item.group==="Optix"&&item.name==="xConnectSites");
      if(!layer)throw new Error("Layerul xConnectSites nu este disponibil.");
      const rows=await sitesInBounds(layer,bounds,loadPart,matchesName);
      if(!rows.length){
        notice.textContent="Nu există puncte cu numele cerut în zona selectată.";
        return;
      }
      const workbook=await siteWorkbook(rows);
      const url=URL.createObjectURL(workbook);
      const link=document.createElement("a");
      link.href=url;
      link.download="Optix-xConnectSites.xlsx";
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(()=>URL.revokeObjectURL(url),30_000);
      notice.textContent=`${rows.length.toLocaleString("ro")} puncte exportate.`;
    }catch(error){
      notice.textContent=error.message||"Exportul nu a reușit. Încearcă din nou.";
    }finally{
      select.disabled=false;
      download.disabled=false;
    }
  });
}

async function sitesInBounds(layer,bounds,loadPart,matchesName){
  const parts=(layer.parts||[layer]).filter(({bounds:[west,south,east,north]})=>
    west<=bounds.getEast()&&east>=bounds.getWest()&&south<=bounds.getNorth()&&north>=bounds.getSouth()
  );
  const rows=[];
  let next=0;
  async function readParts(){
    while(next<parts.length){
      const part=parts[next++];
      const {features}=await loadPart(part.file,false);
      for(const feature of features){
        const name=String(feature.properties?.SiteName??"").trim();
        if(!matchesName(name)||feature.geometry?.type!=="Point")continue;
        const [longitude,latitude]=feature.geometry.coordinates;
        if(Number.isFinite(latitude)&&Number.isFinite(longitude)&&bounds.contains([latitude,longitude])){
          rows.push({name,latitude,longitude});
        }
      }
    }
  }
  await Promise.all(Array.from({length:Math.min(6,parts.length)},readParts));
  return rows.sort((a,b)=>a.name.localeCompare(b.name,"ro")||a.latitude-b.latitude||a.longitude-b.longitude);
}

function siteWorkbook(rows){
  const zip=new JSZip();
  const ns="http://schemas.openxmlformats.org/spreadsheetml/2006/main";
  const rel="http://schemas.openxmlformats.org/officeDocument/2006/relationships";
  const pkg="http://schemas.openxmlformats.org/package/2006/relationships";
  const xml='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>';
  const escaped=value=>String(value).replace(/[&<>]/g,char=>({"&":"&amp;","<":"&lt;",">":"&gt;"})[char]);
  const textCell=(ref,value)=>`<c r="${ref}" t="inlineStr"><is><t>${escaped(value)}</t></is></c>`;
  const numberCell=(ref,value)=>`<c r="${ref}"><v>${value}</v></c>`;
  const lines=rows.map(({name,latitude,longitude},index)=>{
    const r=index+2;
    return `<row r="${r}">${textCell("A"+r,name)}${numberCell("B"+r,latitude)}${numberCell("C"+r,longitude)}</row>`;
  });
  zip.file("[Content_Types].xml",xml+`<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>`);
  zip.file("_rels/.rels",xml+`<Relationships xmlns="${pkg}"><Relationship Id="rId1" Type="${rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>`);
  zip.file("xl/workbook.xml",xml+`<workbook xmlns="${ns}" xmlns:r="${rel}"><sheets><sheet name="Site-uri" sheetId="1" r:id="rId1"/></sheets></workbook>`);
  zip.file("xl/_rels/workbook.xml.rels",xml+`<Relationships xmlns="${pkg}"><Relationship Id="rId1" Type="${rel}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>`);
  zip.file("xl/worksheets/sheet1.xml",xml+`<worksheet xmlns="${ns}"><dimension ref="A1:C${rows.length+1}"/><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols><col min="1" max="1" width="21" customWidth="1"/><col min="2" max="3" width="19" customWidth="1"/></cols><sheetData><row r="1">${textCell("A1","Nume site")}${textCell("B1","Latitudine")}${textCell("C1","Longitudine")}</row>${lines.join("")}</sheetData><autoFilter ref="A1:C${rows.length+1}"/></worksheet>`);
  return zip.generateAsync({type:"blob",compression:"DEFLATE",mimeType:"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"});
}
