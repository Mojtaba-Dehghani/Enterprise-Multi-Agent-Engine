import JsonViewerItem, { JsonViewerItemType } from "./JsonViewerItem";
function JsonViewer({
  data,
  onNodeClick,
}: {
  data: JsonViewerItemType[];
  onNodeClick?: (node: JsonViewerItemType) => void;
}) {
  function handleNodeClick(node: JsonViewerItemType) {
    onNodeClick && onNodeClick(node);
  }
  return (
    <div className="text-xs flex flex-col gap-[2px]">
      {data.map((item, index) => (
        <JsonViewerItem
          key={index}
          item={item}
          handleNodeClick={handleNodeClick}
        />
      ))}
    </div>
  );
}

export default JsonViewer;
