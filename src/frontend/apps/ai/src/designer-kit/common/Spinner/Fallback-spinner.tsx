import { CircularProgress } from "@mui/material";

const BpmsSpinnerComponent = () => {
  return (
    <div className={"flex justify-center items-center h-screen"}>
      <div className="flex flex-col">
        <img src={"/images/logo.svg"} alt="logo" width={60} height={60} />

        <CircularProgress className="mx-auto mt-2 !text-main" />
      </div>
    </div>
  );
};

export default BpmsSpinnerComponent;
