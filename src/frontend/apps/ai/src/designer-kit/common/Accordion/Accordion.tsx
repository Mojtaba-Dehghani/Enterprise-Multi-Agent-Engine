import React from "react";
import {
  KdpaAccordion,
  KdpaAccordionDetails,
  KdpaAccordionSummary,
} from "kdpa-components";
import { MdExpandMore } from "react-icons/md";
import { InfoPopover } from "../InfoPopover";
import { AccordionProps } from "@mui/material/Accordion";

export interface KdpaAccordionProps {
  label: React.ReactNode;
  children: React.ReactNode;
  accordianStyleSx?: object;
  detailStyleSx?: object;
  summaryStyle?: object;
  summaryLabelStyle?: string;
  expandIcon2?: React.ReactNode;
  iconInSummary?: React.ReactNode;
  defaultExpanded?: boolean;
  AccordionSummaryStyle?: object;
  info?: React.ReactNode;
  accordionProps?: Omit<AccordionProps, "children">;
}

function Accordion({
  label,
  children,
  detailStyleSx,
  accordianStyleSx = { boxShadow: "none" },
  summaryStyle,
  summaryLabelStyle,
  expandIcon2,
  iconInSummary,
  info = null,
  AccordionSummaryStyle,
  defaultExpanded = true,
  accordionProps,
}: KdpaAccordionProps) {
  return (
    <KdpaAccordion
      {...accordionProps}
      sx={{
        ...accordianStyleSx,
        bgcolor: (theme: any) => theme.palette.primary.bg_body,
        "& .MuiCollapse-root": {
          backgroundColor: "inherit !important",
        },
        "& .MuiAccordionSummary-content": {
          margin: "0px !important",
          ...AccordionSummaryStyle,
        },
      }}
      defaultExpanded={defaultExpanded}
    >
      <KdpaAccordionSummary
        expandIcon={
          <>
            <MdExpandMore className={"dark:text-white"} /> {expandIcon2}
          </>
        }
        sx={{
          ...summaryStyle,
          bgcolor: (theme: any) => theme.palette.primary.bg_body,
        }}
      >
        {iconInSummary ? (
          <span className="flex flex-row-reverse justify-between items-center w-full">
            {iconInSummary}
            <span className={`${summaryLabelStyle} dark:text-white`}>
              {label}
              {info && (
                <InfoPopover
                  align={"start"}
                  contentClassName={`z-10 max-w-xs `}
                >
                  {info}
                </InfoPopover>
              )}
            </span>
          </span>
        ) : (
          <span className={`${summaryLabelStyle} dark:text-white`}>
            {label}
            {info && (
              <InfoPopover align={"start"} contentClassName={`z-10 max-w-xs `}>
                {info}
              </InfoPopover>
            )}
          </span>
        )}
      </KdpaAccordionSummary>
      <KdpaAccordionDetails sx={detailStyleSx}>{children}</KdpaAccordionDetails>
    </KdpaAccordion>
  );
}

export default Accordion;
