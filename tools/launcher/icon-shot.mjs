// Draws tools/launcher/icon.html as a 1024-pixel picture with a see-through background (used by build.sh).
import { pathToFileURL } from 'node:url';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
export default async page => {
  await page.send('Emulation.setDeviceMetricsOverride', { width: 1024, height: 1024, deviceScaleFactor: 1, mobile: false });
  await page.send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
  await page.goto(pathToFileURL(resolve(dirname(fileURLToPath(import.meta.url)), 'icon.html')).href);
  await page.wait(400);
  await page.shot('icon-1024');
};
