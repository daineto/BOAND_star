(define (problem budget2) (:domain osfond-validation)
 (:init (ready) (static-bonus) (= (total-cost) 0))
 (:utility (= (low) 10) (= (high) 100) (= (safe-value) 50) (= (static-bonus) 3))
 (:bound 2))
