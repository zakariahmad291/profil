import { api } from "@/lib/api";

export async function fetchFile(path, params, fallbackName, { open = false } = {}) {
  const { data, headers } = await api.get(path, { params, responseType: "blob" });
  const name = /filename="([^"]+)"/.exec(headers["content-disposition"] || "")?.[1] || fallbackName;
  const url = URL.createObjectURL(data);
  if (open) {
    window.open(url, "_blank");
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    return;
  }
  const a = document.createElement("a");
  a.href = url; a.download = name; a.click();
  URL.revokeObjectURL(url);
}
