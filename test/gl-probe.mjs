// Reports which graphics driver the test browser uses for WebGL.
export default async page => {
  await page.goto((process.env.URL || 'http://127.0.0.1:8765') + '/index.html?auto');
  const info = await page.eval(`(() => { const c = document.createElement('canvas'); const gl = c.getContext('webgl2'); if (!gl) return 'no webgl2';
    const e = gl.getExtension('WEBGL_debug_renderer_info'); return (e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'unknown') + ' | max texture ' + gl.getParameter(gl.MAX_TEXTURE_SIZE); })()`);
  console.log('WebGL:', info);
};
