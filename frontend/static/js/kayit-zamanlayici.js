/* Kayıt zamanlayıcısı (Web Worker). Sekme arka plandayken ana iş parçacığındaki zamanlayıcılar ve requestAnimationFrame kısılır; */
/* Worker zamanlayıcısı kısılmaz. app.js her tikte bir kayıt karesi çizer. */
let kimlik = null;
onmessage = (e) => {
  if (e.data.komut === 'basla') {
    clearInterval(kimlik);
    kimlik = setInterval(() => postMessage(0), e.data.aralik);
  } else if (e.data.komut === 'dur') {
    clearInterval(kimlik);
    kimlik = null;
  }
};
