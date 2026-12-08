function copyResult(){
 const el=document.getElementById('generatedText');
 if(!el)return;
 navigator.clipboard.writeText(el.value).then(()=>alert('Content copied to clipboard.')).catch(()=>{el.select();document.execCommand('copy');alert('Content copied.');});
}
