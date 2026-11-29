export function notify(
  message: string,
  tone: "success" | "error" | "info" = "info",
) {
  window.dispatchEvent(
    new CustomEvent("app:toast", { detail: { message, tone } }),
  );
}
