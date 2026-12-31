      if !t.goalsAfter.isEmpty then return "recorded_open"
      let observed ← withMCtx t.mctxAfter <| instantiateMVars (mkMVar g)
      let committed ← withMCtx outer <| instantiateMVars (mkMVar g)
      if observed.hasSorry || committed.hasSorry then return "observed_sorry"
      if committed.hasMVar then return "outer_incomplete"
      if observed.hasMVar then
        if val == committed then return "local_pending_outer_match"
        return "local_pending_outer_differs"
      if observed != committed then return "local_outer_differ"
      if val == observed then return "match"
      let strip := fun (e : Expr) => e.replace fun a =>
        if a.isMData then some a.consumeMData else none
      if strip val == strip observed then return "metadata_only"
      return "expression_differs"
