import { KdpaSkeleton } from "kdpa-components";

const SkeletonItem = () => {
  return (
    <div className="p-0 px-2" dir="rtl">
      <div className="rounded-xl">
        <div className="flex my-1 p-1 items-center justify-between">
          {/* <div className="icon"> */}
          <KdpaSkeleton variant="circular" width={32} height={32} />
          {/* </div> */}
          <div className="flex flex-col mx-1 overflow-hidden">
            <KdpaSkeleton variant="text" width={250} height={21} />
            <KdpaSkeleton variant="text" width={160} height={17} />
          </div>
        </div>
      </div>
    </div>
  );
};

export default SkeletonItem;
