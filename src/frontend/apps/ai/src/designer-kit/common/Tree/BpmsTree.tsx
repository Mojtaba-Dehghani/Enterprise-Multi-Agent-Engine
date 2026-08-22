import { useEffect, useState } from "react";
import CheckboxTree from "react-checkbox-tree";

// mui icons
import CheckBoxIcon from "@mui/icons-material/CheckBox";
import KeyboardArrowLeftIcon from "@mui/icons-material/KeyboardArrowLeft";
import KeyboardArrowDownIcon from "@mui/icons-material/KeyboardArrowDown";
import CheckBoxOutlineBlankIcon from "@mui/icons-material/CheckBoxOutlineBlank";
import IndeterminateCheckBoxIcon from "@mui/icons-material/IndeterminateCheckBox";

// default styles
import "react-checkbox-tree/lib/react-checkbox-tree.css";

// override some default styles
import "./BpmsTree.css";

interface TreeNode {
  value: string;
  label: string;
  children?: TreeNode[];
  [key: string]: any;
}

export interface TreeProps {
  nodes: TreeNode[];
  checkedArr?: string[];
  onCheck?: (checked: string[]) => void;
  onExpand?: (expanded: string[], nodeInfo: { value: string }) => void;
  multiSelect?: boolean;
  [key: string]: any;
}

function BpmsTree({
  nodes,
  checkedArr = [],
  onCheck,
  onExpand,
  multiSelect = true,
  ...props
}: TreeProps) {
  const [checkedNodes, setCheckedNodes] = useState(checkedArr);

  const [expandedNodes, setExpandedNodes] = useState([nodes?.[0]?.value]);

  useEffect(() => {
    if (onCheck) onCheck(checkedNodes);
  }, [checkedNodes]);

  function onCheckNode(
    checkedNodeItems: string[],
    nodeInfo: { value: string },
  ) {
    if (multiSelect) {
      setCheckedNodes(checkedNodeItems);
    } else {
      const isCurrentNodeChecked = !!checkedNodes.find(
        (node: string) => node === nodeInfo.value,
      );

      setCheckedNodes(isCurrentNodeChecked ? [] : [nodeInfo.value]);
    }
  }

  function onExpandNode(expandedNodes: string[], nodeInfo: { value: string }) {
    if (onExpand) onExpand(expandedNodes, nodeInfo);
    setExpandedNodes(expandedNodes);
  }

  // function resetTreeCheckedNodes(){
  //   setCheckedNodes([])
  // }

  return (
    <div>
      <CheckboxTree
        icons={{
          leaf: <span />,
          parentOpen: <span />,
          parentClose: <span />,
          check: <CheckBoxIcon color="primary" />,
          expandOpen: <KeyboardArrowDownIcon />,
          uncheck: <CheckBoxOutlineBlankIcon />,
          expandClose: <KeyboardArrowLeftIcon />,
          halfCheck: <IndeterminateCheckBoxIcon color="primary" />,
          // expandAll: <span />,
          // collapseAll: <span />,
        }}
        nodes={nodes}
        onCheck={onCheckNode}
        checked={checkedNodes}
        expanded={expandedNodes}
        onExpand={onExpandNode}
        showNodeTitles
        direction="rtl"
        {...props}
      />
    </div>
  );
}

export default BpmsTree;
