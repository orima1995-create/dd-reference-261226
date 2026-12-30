// Read-only projection of existing Activity registered topic status.
// Do not use this as task authorization, worker liveness, or an instruction to execute.
// Page coverage and duplicate/unknown state checks return HOLD, not a false zero.
function summarize(pages){
 const hold={mode:"HOLD"}, seen=new Set(), cursors=new Set();
 const result={mode:"OK",total:0,in_progress:0,needs_attention:0,complete:0};
 if(!Array.isArray(pages)||!pages.length)return hold;
 for(let n=0;n<pages.length;n++){
  const p=pages[n];
  if(!p||!Array.isArray(p.data)||!Object.hasOwn(p,"next_cursor"))return hold;
  if(n===pages.length-1 ? p.next_cursor!==null : typeof p.next_cursor!=="string"||!p.next_cursor||cursors.has(p.next_cursor))return hold;
  if(p.next_cursor!==null)cursors.add(p.next_cursor);
  for(const i of p.data){
   if(typeof i?.activity_id!=="string"||!i.activity_id||seen.has(i.activity_id)||!["in_progress","needs_attention","complete"].includes(i.status))return hold;
   seen.add(i.activity_id);result.total++;result[i.status]++;
  }
 }
 return result;
}
const cases=[
  [
    "full",
    [
      {
        "data": [
          {
            "activity_id": "a",
            "status": "in_progress"
          },
          {
            "activity_id": "b",
            "status": "complete"
          }
        ],
        "next_cursor": "c"
      },
      {
        "data": [
          {
            "activity_id": "d",
            "status": "needs_attention"
          }
        ],
        "next_cursor": null
      }
    ],
    {
      "mode": "OK",
      "total": 3,
      "in_progress": 1,
      "needs_attention": 1,
      "complete": 1
    }
  ],
  [
    "empty",
    [
      {
        "data": [],
        "next_cursor": null
      }
    ],
    {
      "mode": "OK",
      "total": 0,
      "in_progress": 0,
      "needs_attention": 0,
      "complete": 0
    }
  ],
  [
    "missing page",
    [
      {
        "data": [
          {
            "activity_id": "a",
            "status": "complete"
          }
        ],
        "next_cursor": "c"
      }
    ],
    {
      "mode": "HOLD"
    }
  ],
  [
    "duplicate",
    [
      {
        "data": [
          {
            "activity_id": "a",
            "status": "complete"
          }
        ],
        "next_cursor": "c"
      },
      {
        "data": [
          {
            "activity_id": "a",
            "status": "complete"
          }
        ],
        "next_cursor": null
      }
    ],
    {
      "mode": "HOLD"
    }
  ],
  [
    "bad shape",
    [
      {
        "data": null,
        "next_cursor": null
      }
    ],
    {
      "mode": "HOLD"
    }
  ],
  [
    "unknown status",
    [
      {
        "data": [
          {
            "activity_id": "a",
            "status": "unknown"
          }
        ],
        "next_cursor": null
      }
    ],
    {
      "mode": "HOLD"
    }
  ],
  [
    "cursor repeated",
    [
      {
        "data": [
          {
            "activity_id": "a",
            "status": "complete"
          }
        ],
        "next_cursor": "c"
      },
      {
        "data": [
          {
            "activity_id": "b",
            "status": "complete"
          }
        ],
        "next_cursor": "c"
      },
      {
        "data": [],
        "next_cursor": null
      }
    ],
    {
      "mode": "HOLD"
    }
  ],
  [
    "not last",
    [
      {
        "data": [],
        "next_cursor": null
      },
      {
        "data": [],
        "next_cursor": null
      }
    ],
    {
      "mode": "HOLD"
    }
  ]
];
if(typeof module!=="undefined"&&require.main===module){for(const [name,pages,expected] of cases){if(JSON.stringify(summarize(pages))!==JSON.stringify(expected))throw Error(name);console.log(name,"PASS");}}
if(typeof module!=="undefined")module.exports={summarize};
