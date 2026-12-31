// Windows exe'sinin simgesini ve sürüm bilgisini değiştirir: exe_isle.mjs <resedit klasörü> <girdi.exe> <çıktı.exe> <simge.ico> <sürüm>
// Sürüm, uygulamanınki değil tabanınkidir: exe yalnızca taban değişince değişir ve her güncellemede yeniden inmez.
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
const [mod, girdi, cikti, ico, surum] = process.argv.slice(2);
const R = await import(pathToFileURL(path.join(mod, 'node_modules/resedit/dist/index.js')));
const exe = R.NtExecutable.from(fs.readFileSync(girdi), { ignoreCert: true });
const res = R.NtExecutableResource.from(exe);
const simge = R.Data.IconFile.from(fs.readFileSync(ico)).icons.map((i) => i.data);
for (const g of R.Resource.IconGroupEntry.fromEntries(res.entries)) R.Resource.IconGroupEntry.replaceIconsForResource(res.entries, g.id, g.lang, simge);
const [a, b, c] = surum.split('.').map(Number);
for (const v of R.Resource.VersionInfo.fromEntries(res.entries)) {
  v.setFileVersion(a, b, c, 0); v.setProductVersion(a, b, c, 0);
  for (const dil of v.getAllLanguagesForStringValues()) {
    v.setStringValues(dil, { FileDescription: 'NogAi Studio', ProductName: 'NogAi Studio', InternalName: 'NogAi Studio', OriginalFilename: 'NogAi Studio.exe', CompanyName: 'NogAi Studio' });
    v.removeStringValue(dil, 'LegalCopyright');
  }
  v.outputToResourceEntries(res.entries);
}
res.outputResource(exe);
fs.writeFileSync(cikti, Buffer.from(exe.generate()));
