import { useEffect, useRef } from "react";
import * as monaco from "monaco-editor/editor/editor.api";
import "monaco-editor/languages/definitions/cpp/register";
import Worker from "monaco-editor/editor/editor.worker?worker";
Object.assign(self, { MonacoEnvironment: { getWorker: () => new Worker() } });
export default function Source({
  value,
  line,
}: {
  value: string;
  line?: number;
}) {
  const root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!root.current) return;
    const model = monaco.editor.createModel(value, "cpp");
    const editor = monaco.editor.create(root.current, {
      model,
      theme: "vs-dark",
      readOnly: true,
      automaticLayout: true,
      minimap: { enabled: false },
      fontSize: 14,
      scrollBeyondLastLine: false,
      ariaLabel: "Bundled sample source code",
      wordWrap: "on",
    });
    if (line && line <= model.getLineCount()) {
      editor.createDecorationsCollection([
        {
          range: new monaco.Range(line, 1, line, 1),
          options: { isWholeLine: true, className: "marked-line" },
        },
      ]);
      editor.revealLineInCenter(line);
    }
    return () => {
      editor.dispose();
      model.dispose();
    };
  }, [value, line]);
  return <div className="editor" ref={root} />;
}
