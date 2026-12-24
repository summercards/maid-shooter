// Vite serves files normally. The portable build carries the same files in
// inert script elements, decoded lazily as each character is selected.
const urls = new Map<string, string>()
export function asset(path:string) {
  const cached = urls.get(path)
  if (cached) return cached
  const source = document.getElementById('file:'+path)
  if (!source) return path
  const binary = atob(source.textContent!)
  const bytes = new Uint8Array(binary.length)
  for(let i=0;i<bytes.length;i++) bytes[i] = binary.charCodeAt(i)
  const url=URL.createObjectURL(new Blob([bytes],{type:source.dataset.mime}))
  urls.set(path,url)
  source.remove()
  return url
}
