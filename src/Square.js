// import React, {Component} from "react";

// function Square({ value, onClick, disabled }) {
//     return (
//         <button
//             className={`square ${value ? value.toLowerCase() : ""}`}
//             onClick={onClick}
//             disabled={disabled}
//         >
//             {value}
//         </button>
//     );
// }

// export default Square;


// import { useState } from 'react';

// function Square() {
//   const [value, setValue] = useState(null);

//   function handleClick() {
//     setValue('X');
//   }

//   return (
//     <button
//       className="square"
//       onClick={handleClick}
//     >
//       {value}
//     </button>
//   );
// }

// export default function Board() {
//   return (
//     <>
//       <div className="board-row">
//         <Square />
//         <Square />
//         <Square />
//       </div>
//       <div className="board-row">
//         <Square />
//         <Square />
//         <Square />
//       </div>
//       <div className="board-row">
//         <Square />
//         <Square />
//         <Square />
//       </div>
//     </>
//   );
// }
