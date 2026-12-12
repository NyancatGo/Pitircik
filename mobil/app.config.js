/* global __dirname */
// app.json'daki ayarların üstüne derleme anında iki şey ekler:
// 1) Ayarlar ekranında görünen kısa commit (sahnede hangi sürümün kurulu olduğu belli olsun).
// 2) Android release küçültmesi (R8 + kullanılmayan kaynakları atma). Yeni APK açılışta çökerse
//    PITIRCIK_KUCULT=0 ile kapatıp yeniden derle.
const { execSync } = require('child_process');

function kisaCommit() {
  try {
    const commit = execSync('git rev-parse --short HEAD', { cwd: __dirname, stdio: ['ignore', 'pipe', 'ignore'] })
      .toString().trim();
    const kirli = execSync('git status --porcelain -- .', { cwd: __dirname, stdio: ['ignore', 'pipe', 'ignore'] })
      .toString().trim() !== '';
    return /^[0-9a-f]{4,40}$/.test(commit) ? commit + (kirli ? '+' : '') : null;
  } catch {
    return null;
  }
}

module.exports = ({ config }) => {
  const kucult = process.env.PITIRCIK_KUCULT !== '0';
  const plugins = (config.plugins ?? []).map((eklenti) => {
    if (!Array.isArray(eklenti) || eklenti[0] !== 'expo-build-properties') return eklenti;
    const [ad, secenek = {}] = eklenti;
    return [ad, {
      ...secenek,
      android: {
        ...secenek.android,
        enableMinifyInReleaseBuilds: kucult,
        enableShrinkResourcesInReleaseBuilds: kucult,
      },
    }];
  });
  return {
    ...config,
    plugins,
    extra: { ...config.extra, commit: kisaCommit() },
  };
};
