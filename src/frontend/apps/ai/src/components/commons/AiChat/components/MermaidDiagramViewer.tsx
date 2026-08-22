import Dialog from '@mui/material/Dialog';
import DialogContent from '@mui/material/DialogContent';
import IconButton from '@mui/material/IconButton';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  HiArrowsPointingOut,
  HiMagnifyingGlassMinus,
  HiMagnifyingGlassPlus,
  HiXMark,
} from 'react-icons/hi2';
import { TbZoomReset } from 'react-icons/tb';
import { TransformComponent, TransformWrapper, useControls } from 'react-zoom-pan-pinch';

interface MermaidZoomSurfaceProps {
  svg: string;
  className?: string;
  onFullscreen?: () => void;
}

function MermaidZoomControls({ onFullscreen }: { onFullscreen?: () => void }) {
  const { zoomIn, zoomOut, resetTransform } = useControls();
  const { t } = useTranslation();

  return (
    <div className='absolute inset-e-1 top-1 z-10 flex items-center gap-0.5 rounded-md border border-gray-200/80 bg-white/95 p-0.5 shadow-sm backdrop-blur-sm dark:border-gray-600 dark:bg-gray-900/95'>
      <IconButton
        size='small'
        onClick={() => {
          zoomIn();
        }}
        aria-label={t('sidebars.left.ai_agent.mermaid_zoom_in')}
      >
        <HiMagnifyingGlassPlus size={16} className='text-gray-600 dark:text-gray-300' />
      </IconButton>
      <IconButton
        size='small'
        onClick={() => {
          zoomOut();
        }}
        aria-label={t('sidebars.left.ai_agent.mermaid_zoom_out')}
      >
        <HiMagnifyingGlassMinus size={16} className='text-gray-600 dark:text-gray-300' />
      </IconButton>
      <IconButton
        size='small'
        onClick={() => {
          resetTransform();
        }}
        aria-label={t('sidebars.left.ai_agent.mermaid_reset_zoom')}
      >
        <TbZoomReset size={16} className='text-gray-600 dark:text-gray-300' />
      </IconButton>
      {onFullscreen ? (
        <IconButton
          size='small'
          onClick={() => {
            onFullscreen();
          }}
          aria-label={t('sidebars.left.ai_agent.mermaid_fullscreen')}
        >
          <HiArrowsPointingOut size={16} className='text-gray-600 dark:text-gray-300' />
        </IconButton>
      ) : null}
    </div>
  );
}

function MermaidZoomSurface({
  svg,
  className,
  onFullscreen,
}: MermaidZoomSurfaceProps) {
  return (
    <div className={`relative overflow-hidden ${className ?? ''}`}>
      <TransformWrapper
        initialScale={1}
        minScale={0.25}
        maxScale={5}
        centerOnInit
        wheel={{ step: 0.08 }}
        doubleClick={{ mode: 'zoomIn' }}
      >
        <MermaidZoomControls onFullscreen={onFullscreen} />
        <TransformComponent
          wrapperStyle={{ width: '100%', height: '100%' }}
          contentStyle={{
            width: '100%',
            height: '100%',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <div
            className='p-3 [&_svg]:h-auto [&_svg]:max-w-none'
            // eslint-disable-next-line @typescript-eslint/naming-convention -- React API
            dangerouslySetInnerHTML={{ __html: svg }}
          />
        </TransformComponent>
      </TransformWrapper>
    </div>
  );
}

interface MermaidDiagramViewerProps {
  svg: string;
}

export const MermaidDiagramViewer = ({ svg }: MermaidDiagramViewerProps) => {
  const { t } = useTranslation();
  const [fullscreenOpen, setFullscreenOpen] = useState(false);

  return (
    <>
      <div className='rounded border border-gray-200 bg-white dark:border-gray-600 dark:bg-gray-900'>
        <MermaidZoomSurface
          svg={svg}
          className='h-52'
          onFullscreen={() => {
            setFullscreenOpen(true);
          }}
        />
      </div>

      <Dialog
        open={fullscreenOpen}
        onClose={() => {
          setFullscreenOpen(false);
        }}
        fullScreen
        PaperProps={{ className: 'bg-white dark:bg-gray-900' }}
      >
        <div className='flex items-center justify-between border-b border-gray-200 px-3 py-2 dark:border-gray-700'>
          <span className='text-sm text-gray-700 dark:text-gray-300'>
            {t('sidebars.left.ai_agent.mermaid_diagram')}
          </span>
          <IconButton
            onClick={() => {
              setFullscreenOpen(false);
            }}
            aria-label={t('sidebars.left.ai_agent.mermaid_close_fullscreen')}
          >
            <HiXMark size={20} className='text-gray-600 dark:text-gray-300' />
          </IconButton>
        </div>
        <DialogContent className='flex! flex-1! overflow-hidden! p-0!'>
          <MermaidZoomSurface svg={svg} className='h-full min-h-[calc(100vh-3.5rem)] w-full' />
        </DialogContent>
      </Dialog>
    </>
  );
};
