// Selection is fixed for the lifetime of a loaded document. The published game
// lives outside this lab and does not import it.
const query=new URLSearchParams(globalThis.location?.search??'')
export const sample=globalThis.__labVariant??(query.get('look')!=='old')
export const neutral=query.has('clean')
