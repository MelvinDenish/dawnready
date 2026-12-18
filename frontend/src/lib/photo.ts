/** Resize any camera photo (incl. HEIC→canvas where supported) to a ≤1600px JPEG for Rekognition. */
export async function toJpeg(file: File, max = 1600): Promise<Blob> {
  const url = URL.createObjectURL(file)
  try {
    const img = await new Promise<HTMLImageElement>((res, rej) => {
      const i = new Image()
      i.onload = () => res(i)
      i.onerror = () => rej(new Error('This photo format is not supported — try a JPEG or PNG.'))
      i.src = url
    })
    const scale = Math.min(1, max / Math.max(img.width, img.height))
    const c = document.createElement('canvas')
    c.width = Math.round(img.width * scale)
    c.height = Math.round(img.height * scale)
    c.getContext('2d')!.drawImage(img, 0, 0, c.width, c.height)
    return await new Promise((res, rej) => c.toBlob(b => (b ? res(b) : rej(new Error('Could not process photo'))), 'image/jpeg', 0.88))
  } finally {
    URL.revokeObjectURL(url)
  }
}

export async function uploadPresigned(upload: { url: string; fields: Record<string, string> }, blob: Blob) {
  const fd = new FormData()
  Object.entries(upload.fields).forEach(([k, v]) => fd.append(k, v))
  fd.append('file', blob, 'ground.jpg')
  const r = await fetch(upload.url, { method: 'POST', body: fd })
  if (!r.ok) throw new Error(`Upload failed (${r.status})`)
}

export function deviceId() {
  let id = localStorage.getItem('dr-device')
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem('dr-device', id)
  }
  return id
}
