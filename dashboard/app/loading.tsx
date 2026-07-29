export default function Loading() {
  return (
    <div className="flex h-screen items-center justify-center bg-neutral-950 text-neutral-400 font-sans">
      <div className="flex items-center gap-2">
        <div className="w-2.5 h-2.5 bg-blue-500 rounded-full animate-bounce" />
        <div className="w-2.5 h-2.5 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: "0.15s" }} />
        <div className="w-2.5 h-2.5 bg-blue-500 rounded-full animate-bounce" style={{ animationDelay: "0.3s" }} />
      </div>
    </div>
  );
}
