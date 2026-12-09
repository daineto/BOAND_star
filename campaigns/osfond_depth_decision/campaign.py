"""Definition 1: exploratory depth selection before revising the main campaign."""
CAMPAIGN = 'osfond_depth_decision'
VERSION = '1'
CONFIGURATIONS = ('fixed2','fixed4','fixed6','call-quota32-max6')
# Screening: upper-median numeric task of each domain at 1x and 2x,
# plus the eight previously declared diagnostic queries (deduplicated).
# Confirmation: explicit frozen query file selected from screening, two new repeats.
