// The title screen, as it first appears (and a second look a few seconds later, to see that it moves).
export default async function (page) {
  await page.goto((process.env.URL || 'http://127.0.0.1:8765') + '/index.html');
  await page.until('window.World && window.World.built', 30000);
  await page.wait(2500);
  await page.shot('title-a');
  await page.wait(4000);
  await page.shot('title-b');
}
